"""Condition A's retriever: BM25 over row-text chunks of the CSVs.

Kept deliberately plain, the way a first CSV RAG pipeline is usually built:

  Chunking   One chunk per CSV row. The five per-institution files give 45
             rows each (225 chunks); programs gives 8,034 chunks. Each chunk
             is "column: value" pairs for every column in that row, with
             blank cells written as "(blank)". Rows from the per-institution
             files that lack a name column get the institution name prepended
             (a UNITID-only row could never match a question by name).
  Scoring    Okapi BM25, k1 = 1.5, b = 0.75, implemented below (no library).
  Tokens     Lowercase; runs of letters/digits, keeping dotted codes such as
             11.0701 as one token; underscores split, so the column name
             ug_tuition_fees_in_state contributes ug, tuition, fees, state.
             A short English stopword list is removed.
  Top-k      Two indexes, searched separately with the question text and
             merged: the top 8 per-institution chunks and the top 12 programs
             chunks (20 chunks in all). Without the split, short programs
             rows crowd out the wide per-institution rows for almost every
             question that names a school.

No embeddings, no reranking, no query rewriting, no LLM in the loop.
"""

import csv
import math
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent / "data"

INST_FILES = ["institutions", "cost-aid", "admissions-enrollment", "offerings", "outcomes"]
K1, B = 1.5, 0.75
TOP_INST, TOP_PROG = 8, 12

STOP = set("""a an and are as at be by did do does for from had has have how in into is it its
of on or that the their them they this to was were what when where which who whom why with
give number all any each per""".split())
TOKEN = re.compile(r"[a-z0-9]+(?:\.[0-9]+)*")


def tokens(text):
    return [t for t in TOKEN.findall(text.lower().replace("_", " ")) if t not in STOP]


def read(name):
    with open(DATA / f"{name}-v1.0.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def row_text(stem, row, name=None):
    head = f"File: {stem}-v1.0.csv"
    if name is not None:
        head += f" | Institution: {name}"
    return head + " | " + "; ".join(f"{k}: {v if v.strip() else '(blank)'}" for k, v in row.items())


def build_chunks():
    """Returns (institution-level chunks, programs chunks), each a list of (id, text)."""
    names = {r["UNITID"]: r["name"] for r in read("institutions")}
    inst = []
    for stem in INST_FILES:
        for r in read(stem):
            inst.append((f"{stem}:{r['UNITID']}",
                         row_text(stem, r, None if stem == "institutions" else names[r["UNITID"]])))
    prog = [(f"programs:{r['UNITID']}:{r['cipcode']}:{r['awlevel_code']}", row_text("programs", r))
            for r in read("programs")]
    return inst, prog


class BM25:
    def __init__(self, chunks):
        self.ids = [c[0] for c in chunks]
        self.text = dict(chunks)
        self.tf = [Counter(tokens(t)) for _, t in chunks]
        self.len = [sum(tf.values()) for tf in self.tf]
        self.avg = sum(self.len) / len(self.len)
        df = Counter()
        for tf in self.tf:
            df.update(tf.keys())
        n = len(chunks)
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}

    def search(self, query, k):
        q = tokens(query)
        scores = []
        for i, tf in enumerate(self.tf):
            s = 0.0
            for t in q:
                f = tf.get(t)
                if f:
                    s += self.idf[t] * f * (K1 + 1) / (f + K1 * (1 - B + B * self.len[i] / self.avg))
            if s > 0:
                scores.append((-s, self.ids[i]))
        scores.sort()  # by score, then chunk id: deterministic
        return [(cid, -neg) for neg, cid in scores[:k]]


class Retriever:
    def __init__(self):
        inst, prog = build_chunks()
        self.inst, self.prog = BM25(inst), BM25(prog)
        self.n_inst, self.n_prog = len(inst), len(prog)

    def retrieve(self, question):
        hits = [(cid, s, self.inst.text[cid]) for cid, s in self.inst.search(question, TOP_INST)]
        hits += [(cid, s, self.prog.text[cid]) for cid, s in self.prog.search(question, TOP_PROG)]
        return hits


if __name__ == "__main__":
    import sys
    r = Retriever()
    print(f"{r.n_inst} per-institution chunks, {r.n_prog} programs chunks")
    for cid, s, _ in r.retrieve(" ".join(sys.argv[1:]) or "Ohio State in-state tuition and fees"):
        print(f"{s:7.2f}  {cid}")
