# Results: do program portfolios recover the Carnegie classes?

45 institutions, 8,034 program rows (UNITID x CIP x award level), 1,065 distinct 6-digit CIP codes. 1,562 rows are programs with no completers in 2023-24; they count as offered but carry no completions weight.

kNN graph with k = 5; Louvain (networkx 3.4.2, resolution 1) run with seeds 0-99; the reported partition is the one found most often, reproduced by the seed shown. Main variant: `levels`.

## Agreement with the reference groupings

| Variant | Seed | Communities | Modularity | ARI Carnegie basic | NMI basic | ARI Carnegie group | NMI group | ARI strata | NMI strata |
|---|---|---|---|---|---|---|---|---|---|
| Programs offered (6-digit CIP x award level), Jaccard | 4 | 4 | 0.442 | 0.147 | 0.510 | 0.196 | 0.445 | 0.098 | 0.529 |
| Programs offered (6-digit CIP, levels collapsed), Jaccard | 0 | 3 | 0.462 | 0.081 | 0.381 | 0.127 | 0.333 | 0.061 | 0.420 |
| Completions (6-digit CIP, levels collapsed), cosine | 0 | 5 | 0.443 | 0.137 | 0.497 | 0.204 | 0.398 | 0.066 | 0.519 |
| Completions by 2-digit CIP family, cosine | 7 | 4 | 0.513 | 0.103 | 0.420 | 0.168 | 0.334 | 0.040 | 0.441 |

Permutation test, main variant (2,000 shuffles of the community labels): carnegie_basic p = 0.0005, carnegie_group p = 0.0005, stratum p = 0.0005.

## Stability across seeds

| Variant | Distinct partitions | Seeds giving the reported one | Communities (seeds) | ARI vs reported (min/mean/max) | ARI Carnegie group (min/mean/max) |
|---|---|---|---|---|---|
| Offered, CIP x level | 10 | 30 | 4: 32, 5: 54, 6: 14 | 0.520 / 0.762 / 1.000 | 0.184 / 0.229 / 0.364 |
| Offered, CIP only | 7 | 75 | 3: 79, 4: 19, 5: 2 | 0.568 / 0.944 / 1.000 | 0.068 / 0.133 / 0.233 |
| Completions, CIP | 6 | 55 | 4: 36, 5: 64 | 0.674 / 0.881 / 1.000 | 0.181 / 0.206 / 0.233 |
| Completions, family | 21 | 25 | 4: 57, 5: 41, 6: 2 | 0.460 / 0.747 / 1.000 | 0.056 / 0.143 / 0.189 |

## Sensitivity to the graph construction (ARI with Carnegie group)

| Variant | knn3 | knn4 | knn5 | knn6 | knn8 | knn10 | top10pct | top5pct |
|---|---|---|---|---|---|---|---|---|
| Offered, CIP x level | 0.251 (6) | 0.295 (5) | 0.196 (4) | 0.233 (4) | 0.232 (5) | 0.186 (4) | 0.228 (20) | 0.228 (26) |
| Offered, CIP only | 0.232 (5) | 0.225 (4) | 0.127 (3) | 0.177 (5) | 0.122 (3) | 0.122 (3) | 0.344 (18) | 0.272 (27) |
| Completions, CIP | 0.086 (7) | 0.111 (5) | 0.204 (5) | 0.162 (4) | 0.169 (4) | 0.182 (4) | 0.314 (16) | 0.164 (25) |
| Completions, family | 0.097 (6) | 0.083 (5) | 0.168 (4) | 0.192 (4) | 0.159 (4) | 0.142 (4) | 0.339 (17) | 0.287 (22) |

Cells: ARI (number of communities), modal partition over the same seeds. `topNpct` keeps the top N% of all 990 pairs by similarity instead of a kNN graph; isolated schools become singleton communities.

## Communities: Programs offered (6-digit CIP x award level), Jaccard

Graph: 45 nodes, 166 edges, 1 component(s).

| Community | Size | Doctoral | Master's | Baccalaureate | Associate's | Special focus 4-year | Special focus 2-year | Tribal |
|---|---|---|---|---|---|---|---|---|
| C1 | 16 | 6 | 2 | 5 |  | 3 |  |  |
| C2 | 12 | 3 | 5 |  |  | 3 | 1 |  |
| C3 | 9 |  |  |  | 6 |  | 2 | 1 |
| C4 | 8 | 7 | 1 |  |  |  |  |  |

- **C1** (Doctoral plurality; median 105 programs offered, CIP x level): Cal State Fullerton, Cal State Northridge, San Jose State, Wesleyan, Howard, UCF, Rose-Hulman, Trine, Midwestern Baptist, St. Francis, NC A&T, Bucknell, Baylor, Richmond, LA Film School, Kennesaw State
  - Characteristic programs: Chemistry, General (40.0501, bachelor's) 88% of members; Criminal Justice/Safety Studies (43.0104, bachelor's) 56% of members; Biology/Biological Sciences, General (26.0101, bachelor's) 88% of members
- **C2** (Master's plurality; median 107 programs offered, CIP x level): Keiser, Mayo Clinic, SNHU, St. John's, Utah Valley, NUC University, WGU, APUS, Chamberlain, Escoffier, Touro California, U of Phoenix
  - Characteristic programs: Computer Systems Networking and Telecommunications (11.0901, bachelor's) 50% of members; Criminal Justice/Law Enforcement Administration (43.0103, bachelor's) 42% of members; Mental Health Counseling/Counselor (51.1508, master's) 42% of members
- **C3** (Associate's plurality; median 151 programs offered, CIP x level): Cuesta, East LA College, CT State, Ivy Tech, Tarrant County, NOVA, Fond du Lac, Ultimate Medical, Jersey College
  - Characteristic programs: Registered Nursing/Registered Nurse (51.3801, associate's) 89% of members; Automobile/Automotive Mechanics Technology/Technician (47.0604, cert 12 wk-1 yr) 67% of members; Biology/Biological Sciences, General (26.0101, associate's) 67% of members
- **C4** (Doctoral plurality; median 452 programs offered, CIP x level): Arizona State, USC, DePaul, Hunter College, NYU, Ohio State, BYU, U of Washington
  - Characteristic programs: Italian Language and Literature (16.0902, bachelor's) 100% of members; Music Theory and Composition (50.0904, master's) 88% of members; Russian Language and Literature (16.0402, bachelor's) 88% of members

Outside their community's plurality Carnegie group (closest school inside the community, similarity): Cal State Northridge (Master's, in C1; Cal State Fullerton 0.447), San Jose State (Master's, in C1; Cal State Fullerton 0.391), Wesleyan (Baccalaureate, in C1; Richmond 0.199), Keiser (Doctoral, in C2; U of Phoenix 0.120), Rose-Hulman (Special focus 4-year, in C1; Bucknell 0.198), Trine (Baccalaureate, in C1; St. Francis 0.207), Mayo Clinic (Special focus 4-year, in C2; Touro California 0.020), Midwestern Baptist (Special focus 4-year, in C1; LA Film School 0.039), Hunter College (Master's, in C4; BYU 0.204), St. Francis (Baccalaureate, in C1; Trine 0.207), St. John's (Doctoral, in C2; SNHU 0.191), Bucknell (Baccalaureate, in C1; Cal State Fullerton 0.276), Richmond (Baccalaureate, in C1; Bucknell 0.211), Fond du Lac (Tribal, in C3; Cuesta 0.091), LA Film School (Special focus 4-year, in C1; Midwestern Baptist 0.039), Ultimate Medical (Special focus 2-year, in C3; Fond du Lac 0.059), Chamberlain (Special focus 4-year, in C2; Touro California 0.111), Escoffier (Special focus 2-year, in C2; NUC University 0.039), Jersey College (Special focus 2-year, in C3; Fond du Lac 0.024), Touro California (Special focus 4-year, in C2; Chamberlain 0.111), U of Phoenix (Doctoral, in C2; SNHU 0.172).

Weakest nearest neighbor: Mayo Clinic -> USC 0.022, Jersey College -> Fond du Lac 0.024, Midwestern Baptist -> LA Film School 0.039, LA Film School -> Midwestern Baptist 0.039, Escoffier -> NUC University 0.039, Ultimate Medical -> Fond du Lac 0.059.

Online institutions, pairwise similarity (shared programs; top drivers):

- U of Phoenix - APUS: 0.118 (38 shared; Computer Support Specialist (11.1006, bachelor's) [2 schools]; Crisis/Emergency/Disaster Management (43.0302, cert 12 wk-1 yr) [2 schools]; Web/Multimedia Management and Webmaster (11.1004, cert 12 wk-1 yr) [3 schools])
- U of Phoenix - WGU: 0.146 (30 shared; Nursing Administration (51.3802, post-master's cert) [2 schools]; Data Modeling/Warehousing and Database Administration (11.0802, bachelor's) [3 schools]; Network and System Administration/Administrator (11.1001, bachelor's) [3 schools])
- U of Phoenix - SNHU: 0.172 (43 shared; Project Management (52.0211, cert 12 wk-1 yr) [2 schools]; Corrections and Criminal Justice, Other (43.0199, associate's) [3 schools]; Health/Health Care Administration/Management (51.0701, post-master's cert) [3 schools])
- APUS - WGU: 0.066 (17 shared; Educational Leadership and Administration, General (13.0401, postbacc cert) [4 schools]; Health Information/Medical Records Administration/Administrator (51.0706, bachelor's) [7 schools]; Logistics, Materials, and Supply Chain Management (52.0203, bachelor's) [7 schools])
- APUS - SNHU: 0.133 (39 shared; Accounting (52.0301, cert 12 wk-1 yr) [4 schools]; Education, General (13.0101, postbacc cert) [5 schools]; Accounting (52.0301, postbacc cert) [5 schools])
- WGU - SNHU: 0.112 (21 shared; Computer Science (11.0701, associate's) [7 schools]; Management Information Systems, General (52.1201, bachelor's) [7 schools]; Human Resources Management/Personnel Administration, General (52.1001, bachelor's) [9 schools])

## Communities: Programs offered (6-digit CIP, levels collapsed), Jaccard

Graph: 45 nodes, 168 edges, 1 component(s).

| Community | Size | Doctoral | Master's | Baccalaureate | Associate's | Special focus 4-year | Special focus 2-year | Tribal |
|---|---|---|---|---|---|---|---|---|
| C1 | 19 | 2 | 4 |  | 6 | 3 | 3 | 1 |
| C2 | 16 | 5 | 3 | 5 |  | 3 |  |  |
| C3 | 10 | 9 | 1 |  |  |  |  |  |

- **C1** (Associate's plurality; median 100 programs offered, CIP x level): Cuesta, East LA College, CT State, Keiser, Ivy Tech, Mayo Clinic, Tarrant County, Utah Valley, NOVA, NUC University, Fond du Lac, WGU, Ultimate Medical, APUS, Chamberlain, Escoffier, Jersey College, Touro California, U of Phoenix
  - Characteristic programs: Emergency Medical Technology/Technician (EMT Paramedic) (51.0904) 53% of members; Respiratory Care Therapy/Therapist (51.0908) 47% of members; Accounting Technology/Technician and Bookkeeping (52.0302) 47% of members
- **C2** (Doctoral plurality; median 105 programs offered, CIP x level): Cal State Fullerton, Cal State Northridge, San Jose State, Wesleyan, Howard, UCF, Rose-Hulman, Trine, Midwestern Baptist, SNHU, St. Francis, NC A&T, Bucknell, Richmond, LA Film School, Kennesaw State
  - Characteristic programs: Electrical and Electronics Engineering (14.1001) 69% of members; Mechanical Engineering (14.1901) 69% of members; Mathematics, General (27.0101) 88% of members
- **C3** (Doctoral plurality; median 398.5 programs offered, CIP x level): Arizona State, USC, DePaul, Hunter College, NYU, St. John's, Ohio State, Baylor, BYU, U of Washington
  - Characteristic programs: Italian Language and Literature (16.0902) 90% of members; Law (22.0101) 90% of members; Neuroscience (26.1501) 90% of members

Outside their community's plurality Carnegie group (closest school inside the community, similarity): Cal State Northridge (Master's, in C2; Cal State Fullerton 0.454), San Jose State (Master's, in C2; Cal State Fullerton 0.417), Wesleyan (Baccalaureate, in C2; Richmond 0.281), Keiser (Doctoral, in C1; U of Phoenix 0.191), Rose-Hulman (Special focus 4-year, in C2; Trine 0.185), Trine (Baccalaureate, in C2; St. Francis 0.233), Mayo Clinic (Special focus 4-year, in C1; Keiser 0.080), Midwestern Baptist (Special focus 4-year, in C2; LA Film School 0.087), SNHU (Master's, in C2; Kennesaw State 0.258), Hunter College (Master's, in C3; NYU 0.295), St. Francis (Baccalaureate, in C2; Trine 0.233), Bucknell (Baccalaureate, in C2; Cal State Fullerton 0.348), Utah Valley (Master's, in C1; CT State 0.222), Richmond (Baccalaureate, in C2; Wesleyan 0.281), NUC University (Master's, in C1; Tarrant County 0.197), Fond du Lac (Tribal, in C1; Cuesta 0.148), WGU (Master's, in C1; U of Phoenix 0.270), LA Film School (Special focus 4-year, in C2; Midwestern Baptist 0.087), Ultimate Medical (Special focus 2-year, in C1; Fond du Lac 0.077), APUS (Master's, in C1; U of Phoenix 0.219), Chamberlain (Special focus 4-year, in C1; Touro California 0.143), Escoffier (Special focus 2-year, in C1; NUC University 0.037), Jersey College (Special focus 2-year, in C1; Chamberlain 0.077), Touro California (Special focus 4-year, in C1; Chamberlain 0.143), U of Phoenix (Doctoral, in C1; WGU 0.270).

Weakest nearest neighbor: Escoffier -> NUC University 0.037, Ultimate Medical -> Fond du Lac 0.077, Jersey College -> Chamberlain 0.077, Mayo Clinic -> Keiser 0.080, Midwestern Baptist -> LA Film School 0.087, LA Film School -> Midwestern Baptist 0.087.

Online institutions, pairwise similarity (shared programs; top drivers):

- U of Phoenix - APUS: 0.219 (34 shared; Securities Services Administration/Management (43.0112) [3 schools]; Web/Multimedia Management and Webmaster (11.1004) [4 schools]; Cyber/Computer Forensics and Counterterrorism (43.0403) [6 schools])
- U of Phoenix - WGU: 0.270 (27 shared; Cloud Computing (11.0902) [5 schools]; Registered Nursing, Nursing Administration, Nursing Research and Clinical Nursing, Other (51.3899) [5 schools]; Data Modeling/Warehousing and Database Administration (11.0802) [7 schools])
- U of Phoenix - SNHU: 0.209 (27 shared; Project Management (52.0211) [5 schools]; Corrections and Criminal Justice, Other (43.0199) [6 schools]; Mental Health Counseling/Counselor (51.1508) [6 schools])
- APUS - WGU: 0.108 (15 shared; Data Modeling/Warehousing and Database Administration (11.0802) [7 schools]; Network and System Administration/Administrator (11.1001) [8 schools]; Organizational Leadership (52.0213) [8 schools])
- APUS - SNHU: 0.137 (22 shared; Teacher Education and Professional Development, Specific Levels and Methods, Other (13.1299) [9 schools]; Human Services, General (44.0000) [11 schools]; General Studies (24.0102) [15 schools])
- WGU - SNHU: 0.164 (17 shared; Management Information Systems, General (52.1201) [11 schools]; Computer Software Engineering (14.0903) [14 schools]; Human Resources Management/Personnel Administration, General (52.1001) [15 schools])

## Communities: Completions (6-digit CIP, levels collapsed), cosine

Graph: 45 nodes, 169 edges, 1 component(s).

| Community | Size | Doctoral | Master's | Baccalaureate | Associate's | Special focus 4-year | Special focus 2-year | Tribal |
|---|---|---|---|---|---|---|---|---|
| C1 | 12 | 9 |  |  |  | 3 |  |  |
| C2 | 9 | 3 | 1 | 3 |  | 2 |  |  |
| C3 | 8 | 3 | 3 | 1 | 1 |  |  |  |
| C4 | 8 |  | 2 |  | 5 |  |  | 1 |
| C5 | 8 | 1 | 2 | 1 |  | 1 | 3 |  |

- **C1** (Doctoral plurality; median 322.5 programs offered, CIP x level): Arizona State, USC, DePaul, Rose-Hulman, Midwestern Baptist, NYU, Ohio State, Baylor, BYU, U of Washington, LA Film School, Kennesaw State
  - Characteristic programs: Music Theory and Composition (50.0904) 67% of members; Biochemistry (26.0202) 83% of members; Law (22.0101) 67% of members
- **C2** (Doctoral plurality; median 84 programs offered, CIP x level): Wesleyan, Howard, UCF, Trine, Mayo Clinic, Hunter College, NC A&T, Bucknell, Touro California
  - Characteristic programs: Physical Therapy/Therapist (51.2308) 56% of members; Bioengineering and Biomedical Engineering (14.0501) 56% of members; Environmental Studies (03.0103) 56% of members
- **C3** (Doctoral plurality; median 167.5 programs offered, CIP x level): Cal State Fullerton, Cal State Northridge, San Jose State, Ivy Tech, SNHU, St. John's, Richmond, U of Phoenix
  - Characteristic programs: Secondary Education and Teaching (13.1205) 75% of members; Taxation (52.1601) 62% of members; Fine/Studio Arts, General (50.0702) 75% of members
- **C4** (Associate's plurality; median 158.5 programs offered, CIP x level): Cuesta, East LA College, CT State, Tarrant County, Utah Valley, NOVA, Fond du Lac, APUS
  - Characteristic programs: Substance Abuse/Addiction Counseling (51.1501) 88% of members; Automobile/Automotive Mechanics Technology/Technician (47.0604) 75% of members; Legal Assistant/Paralegal (22.0302) 75% of members
- **C5** (Special focus 2-year plurality; median 31.5 programs offered, CIP x level): Keiser, St. Francis, NUC University, WGU, Ultimate Medical, Chamberlain, Escoffier, Jersey College
  - Characteristic programs: Nursing Education (51.3203) 38% of members; Cooking and Related Culinary Arts, General (12.0500) 38% of members; Baking and Pastry Arts/Baker/Pastry Chef (12.0501) 38% of members

Outside their community's plurality Carnegie group (closest school inside the community, similarity): Cal State Northridge (Master's, in C3; Cal State Fullerton 0.903), San Jose State (Master's, in C3; Cal State Fullerton 0.852), Wesleyan (Baccalaureate, in C2; Howard 0.441), Keiser (Doctoral, in C5; Chamberlain 0.684), Ivy Tech (Associate's, in C3; SNHU 0.355), Rose-Hulman (Special focus 4-year, in C1; Arizona State 0.484), Trine (Baccalaureate, in C2; NC A&T 0.414), Mayo Clinic (Special focus 4-year, in C2; Howard 0.114), Midwestern Baptist (Special focus 4-year, in C1; Baylor 0.038), SNHU (Master's, in C3; U of Phoenix 0.841), Hunter College (Master's, in C2; Howard 0.533), St. Francis (Baccalaureate, in C5; Keiser 0.440), Bucknell (Baccalaureate, in C2; Howard 0.493), Utah Valley (Master's, in C4; Tarrant County 0.908), Richmond (Baccalaureate, in C3; U of Phoenix 0.782), NUC University (Master's, in C5; Keiser 0.402), Fond du Lac (Tribal, in C4; Cuesta 0.756), WGU (Master's, in C5; Keiser 0.565), LA Film School (Special focus 4-year, in C1; DePaul 0.131), APUS (Master's, in C4; NOVA 0.647), Chamberlain (Special focus 4-year, in C5; Jersey College 0.859), Touro California (Special focus 4-year, in C2; UCF 0.121).

Weakest nearest neighbor: Midwestern Baptist -> Baylor 0.038, Mayo Clinic -> Howard 0.114, Escoffier -> NUC University 0.118, LA Film School -> DePaul 0.131, Touro California -> St. John's 0.164, Ivy Tech -> SNHU 0.355.

Online institutions, pairwise similarity (shared programs; top drivers):

- U of Phoenix - APUS: 0.751 (25 shared; Business Administration and Management, General (52.0201) 96% of score; Computer and Information Systems Security/Auditing/Information Assurance (11.1003) 1% of score; Information Technology (11.0103) 1% of score)
- U of Phoenix - WGU: 0.560 (24 shared; Business Administration and Management, General (52.0201) 81% of score; Registered Nursing/Registered Nurse (51.3801) 4% of score; Health/Health Care Administration/Management (51.0701) 3% of score)
- U of Phoenix - SNHU: 0.841 (21 shared; Business Administration and Management, General (52.0201) 96% of score; Corrections and Criminal Justice, Other (43.0199) 1% of score; Human Resources Management/Personnel Administration, General (52.1001) 1% of score)
- APUS - WGU: 0.446 (14 shared; Business Administration and Management, General (52.0201) 80% of score; Computer and Information Systems Security/Auditing/Information Assurance (11.1003) 10% of score; Registered Nursing/Registered Nurse (51.3801) 3% of score)
- APUS - SNHU: 0.745 (21 shared; Business Administration and Management, General (52.0201) 85% of score; General Studies (24.0102) 8% of score; Computer and Information Systems Security/Auditing/Information Assurance (11.1003) 2% of score)
- WGU - SNHU: 0.499 (17 shared; Business Administration and Management, General (52.0201) 80% of score; Computer and Information Systems Security/Auditing/Information Assurance (11.1003) 6% of score; Registered Nursing/Registered Nurse (51.3801) 6% of score)

## Communities: Completions by 2-digit CIP family, cosine

Graph: 45 nodes, 160 edges, 1 component(s).

| Community | Size | Doctoral | Master's | Baccalaureate | Associate's | Special focus 4-year | Special focus 2-year | Tribal |
|---|---|---|---|---|---|---|---|---|
| C1 | 20 | 11 | 3 | 3 |  | 3 |  |  |
| C2 | 10 | 4 | 3 | 2 | 1 |  |  |  |
| C3 | 9 | 1 | 1 |  | 1 | 3 | 3 |  |
| C4 | 6 |  | 1 |  | 4 |  |  | 1 |

- **C1** (Doctoral plurality; median 193.5 programs offered, CIP x level): Arizona State, Cal State Northridge, San Jose State, USC, Wesleyan, Howard, UCF, Rose-Hulman, Trine, Midwestern Baptist, Hunter College, NYU, NC A&T, Ohio State, Bucknell, Baylor, BYU, U of Washington, LA Film School, Kennesaw State
  - Characteristic programs: Philosophy and Religious Studies (38) 80% of members; Mathematics and Statistics (27) 90% of members; Physical Sciences (40) 90% of members
- **C2** (Doctoral plurality; median 129.5 programs offered, CIP x level): Cal State Fullerton, DePaul, SNHU, St. Francis, St. John's, NOVA, Richmond, WGU, APUS, U of Phoenix
  - Characteristic programs: English Language and Literature/Letters (23) 90% of members; Homeland Security, Law Enforcement, Firefighting and Related Protective Services (43) 80% of members; Computer and Information Sciences and Support Services (11) 100% of members
- **C3** (Special focus 4-year plurality; median 18 programs offered, CIP x level): Keiser, Ivy Tech, Mayo Clinic, NUC University, Ultimate Medical, Chamberlain, Escoffier, Jersey College, Touro California
  - Characteristic programs: Culinary, Entertainment, and Personal Services (12) 44% of members; Construction Trades (46) 22% of members; Precision Production (48) 22% of members
- **C4** (Associate's plurality; median 158.5 programs offered, CIP x level): Cuesta, East LA College, CT State, Tarrant County, Utah Valley, Fond du Lac
  - Characteristic programs: Mechanic and Repair Technologies/Technicians (47) 83% of members; Family and Consumer Sciences/Human Sciences (19) 100% of members; Construction Trades (46) 67% of members

Outside their community's plurality Carnegie group (closest school inside the community, similarity): Cal State Northridge (Master's, in C1; UCF 0.927), San Jose State (Master's, in C1; Arizona State 0.922), Wesleyan (Baccalaureate, in C1; Bucknell 0.658), Keiser (Doctoral, in C3; Ultimate Medical 0.946), Ivy Tech (Associate's, in C3; Keiser 0.853), Rose-Hulman (Special focus 4-year, in C1; NC A&T 0.670), Trine (Baccalaureate, in C1; NC A&T 0.797), Midwestern Baptist (Special focus 4-year, in C1; Baylor 0.043), SNHU (Master's, in C2; U of Phoenix 0.949), Hunter College (Master's, in C1; UCF 0.706), St. Francis (Baccalaureate, in C2; NOVA 0.833), Bucknell (Baccalaureate, in C1; BYU 0.788), Utah Valley (Master's, in C4; Cuesta 0.961), NOVA (Associate's, in C2; St. Francis 0.833), Richmond (Baccalaureate, in C2; St. John's 0.862), NUC University (Master's, in C3; Keiser 0.759), Fond du Lac (Tribal, in C4; East LA College 0.834), WGU (Master's, in C2; St. John's 0.757), LA Film School (Special focus 4-year, in C1; Wesleyan 0.360), Ultimate Medical (Special focus 2-year, in C3; Chamberlain 0.998), APUS (Master's, in C2; SNHU 0.935), Escoffier (Special focus 2-year, in C3; NUC University 0.611), Jersey College (Special focus 2-year, in C3; Chamberlain 1.000).

Weakest nearest neighbor: Midwestern Baptist -> Baylor 0.043, LA Film School -> Wesleyan 0.360, Escoffier -> NUC University 0.611, Wesleyan -> Bucknell 0.658, Rose-Hulman -> NC A&T 0.670, Hunter College -> UCF 0.706.

Online institutions, pairwise similarity (shared programs; top drivers):

- U of Phoenix - APUS: 0.914 (11 shared; Business, Management, Marketing, and Related Support Services (52) 84% of score; Health Professions and Related Programs (51) 9% of score; Homeland Security, Law Enforcement, Firefighting and Related Protective Services (43) 3% of score)
- U of Phoenix - WGU: 0.706 (4 shared; Business, Management, Marketing, and Related Support Services (52) 63% of score; Health Professions and Related Programs (51) 23% of score; Education (13) 7% of score)
- U of Phoenix - SNHU: 0.949 (11 shared; Business, Management, Marketing, and Related Support Services (52) 85% of score; Health Professions and Related Programs (51) 7% of score; Computer and Information Sciences and Support Services (11) 4% of score)
- APUS - WGU: 0.594 (6 shared; Business, Management, Marketing, and Related Support Services (52) 69% of score; Health Professions and Related Programs (51) 19% of score; Computer and Information Sciences and Support Services (11) 11% of score)
- APUS - SNHU: 0.935 (18 shared; Business, Management, Marketing, and Related Support Services (52) 79% of score; Computer and Information Sciences and Support Services (11) 5% of score; Health Professions and Related Programs (51) 5% of score)
- WGU - SNHU: 0.636 (5 shared; Business, Management, Marketing, and Related Support Services (52) 68% of score; Health Professions and Related Programs (51) 15% of score; Computer and Information Sciences and Support Services (11) 12% of score)

## Nearest neighbors, main variant (Programs offered (6-digit CIP x award level), Jaccard)

| School | Carnegie group | Community | Nearest | Similarity | Shared | Rarest shared programs (schools offering) |
|---|---|---|---|---|---|---|
| Arizona State | Doctoral | C4 | U of Washington | 0.201 | 217 | Environmental Design/Architecture (04.0401, bachelor's) (2); American Indian/Native American Studies (05.0202, bachelor's) (2); Information Technology (11.0103, doctorate (research)) (2) |
| Cal State Fullerton | Doctoral | C1 | Cal State Northridge | 0.447 | 93 | Educational Leadership and Administration, General (13.0401, doctorate (professional)) (2); Community College Administration (13.0407, doctorate (research)) (2); Rhetoric and Composition (23.1304, master's) (4) |
| Cal State Northridge | Master's | C1 | Cal State Fullerton | 0.447 | 93 | Educational Leadership and Administration, General (13.0401, doctorate (professional)) (2); Community College Administration (13.0407, doctorate (research)) (2); Rhetoric and Composition (23.1304, master's) (4) |
| Cuesta | Associate's | C3 | East LA College | 0.281 | 68 | Women's Studies (05.0207, associate's) (2); Journalism (09.0401, cert 12 wk-1 yr) (2); Journalism (09.0401, associate's) (2) |
| East LA College | Associate's | C3 | Cuesta | 0.281 | 68 | Women's Studies (05.0207, associate's) (2); Journalism (09.0401, cert 12 wk-1 yr) (2); Journalism (09.0401, associate's) (2) |
| San Jose State | Master's | C1 | Cal State Fullerton | 0.391 | 95 | Natural Sciences (30.1801, master's) (3); Rhetoric and Composition (23.1304, master's) (4); Athletic Training/Trainer (51.0913, bachelor's) (4) |
| USC | Doctoral | C4 | U of Washington | 0.231 | 219 | Comparative Law (22.0206, master's) (2); Physiology, Pathology, and Related Sciences, Other (26.0999, master's) (2); Behavioral Sciences (30.1701, doctorate (research)) (2) |
| CT State | Associate's | C3 | Ivy Tech | 0.176 | 92 | Landscaping and Groundskeeping (01.0605, cert 12 wk-1 yr) (2); Information Science/Studies (11.0401, associate's) (2); Computer Science (11.0701, cert 12 wk-1 yr) (2) |
| Wesleyan | Baccalaureate | C1 | Richmond | 0.199 | 26 | Ancient Studies/Civilization (30.2201, bachelor's) (2); Russian Studies (05.0110, bachelor's) (3); Molecular Biochemistry (26.0205, bachelor's) (3) |
| Howard | Doctoral | C1 | Cal State Fullerton | 0.242 | 53 | Radio and Television (09.0701, bachelor's) (6); Economics, General (45.0601, master's) (6); Art/Art Studies, General (50.0701, master's) (8) |
| UCF | Doctoral | C1 | San Jose State | 0.245 | 90 | English Language and Literature, General (23.0101, postbacc cert) (2); Advertising (09.0903, bachelor's) (5); Artificial Intelligence (11.0102, master's) (5) |
| Keiser | Doctoral | C2 | U of Phoenix | 0.120 | 30 | Health/Health Care Administration/Management (51.0701, doctorate (research)) (2); Higher Education/Higher Education Administration (13.0406, post-master's cert) (3); Industrial and Organizational Psychology (42.2804, doctorate (research)) (3) |
| DePaul | Doctoral | C4 | Baylor | 0.198 | 96 | Communication, General (09.0100, master's) (2); Applied Statistics, General (27.0601, master's) (2); Astrophysics (40.0202, bachelor's) (2) |
| Ivy Tech | Associate's | C3 | CT State | 0.176 | 92 | Landscaping and Groundskeeping (01.0605, cert 12 wk-1 yr) (2); Information Science/Studies (11.0401, associate's) (2); Computer Science (11.0701, cert 12 wk-1 yr) (2) |
| Rose-Hulman | Special focus 4-year | C1 | Bucknell | 0.198 | 19 | Environmental/Environmental Health Engineering (14.1401, master's) (7); Bioengineering and Biomedical Engineering (14.0501, bachelor's) (9); Chemical Engineering (14.0701, master's) (11) |
| Trine | Baccalaureate | C1 | St. Francis | 0.207 | 18 | Education, General (13.0101, bachelor's) (6); Elementary Education and Teaching (13.1202, postbacc cert) (6); Communication, General (09.0100, bachelor's) (7) |
| Mayo Clinic | Special focus 4-year | C2 | USC | 0.022 | 11 | Biochemistry and Molecular Biology (26.0210, master's) (2); Molecular Pharmacology (26.1002, doctorate (research)) (2); Molecular Pharmacology (26.1002, master's) (2) |
| Midwestern Baptist | Special focus 4-year | C1 | LA Film School | 0.039 | 2 | Communication, General (09.0100, bachelor's) (7); Graphic Design (50.0409, bachelor's) (10) |
| SNHU | Master's | C2 | St. John's | 0.191 | 53 | International Relations and Affairs (45.0901, postbacc cert) (2); Business Statistics (52.1302, master's) (3); Finance, General (52.0801, postbacc cert) (4) |
| Hunter College | Master's | C4 | BYU | 0.204 | 95 | Mass Communication/Media Studies (09.0102, master's) (3); Family and Consumer Sciences/Home Economics Teacher Education (13.1308, bachelor's) (3); Drama and Dance Teacher Education (13.1324, bachelor's) (4) |
| NYU | Doctoral | C4 | U of Washington | 0.235 | 217 | East Asian Studies (05.0104, doctorate (research)) (2); Near and Middle Eastern Studies (05.0108, doctorate (research)) (2); Near and Middle Eastern Studies (05.0108, master's) (2) |
| St. Francis | Baccalaureate | C1 | Trine | 0.207 | 18 | Education, General (13.0101, bachelor's) (6); Elementary Education and Teaching (13.1202, postbacc cert) (6); Communication, General (09.0100, bachelor's) (7) |
| St. John's | Doctoral | C2 | SNHU | 0.191 | 53 | International Relations and Affairs (45.0901, postbacc cert) (2); Business Statistics (52.1302, master's) (3); Finance, General (52.0801, postbacc cert) (4) |
| NC A&T | Doctoral | C1 | UCF | 0.183 | 59 | Industrial Engineering (14.3501, postbacc cert) (2); Criminal Justice/Safety Studies (43.0104, doctorate (research)) (2); Systems Engineering (14.2701, postbacc cert) (3) |
| Ohio State | Doctoral | C4 | U of Washington | 0.242 | 226 | Comparative and Laboratory Animal Medicine (01.8102, master's) (2); Women's Studies (05.0207, doctorate (research)) (2); Teaching English as a Second or Foreign Language/ESL Language Instructor (13.1401, bachelor's) (2) |
| Bucknell | Baccalaureate | C1 | Cal State Fullerton | 0.276 | 45 | Environmental/Environmental Health Engineering (14.1401, master's) (7); Women's Studies (05.0207, bachelor's) (9); Education, General (13.0101, master's) (9) |
| Baylor | Doctoral | C1 | BYU | 0.263 | 108 | Electrical and Computer Engineering (14.4701, doctorate (research)) (2); Exercise Science and Kinesiology (31.0505, doctorate (research)) (3); Conducting (50.0906, master's) (3) |
| Tarrant County | Associate's | C3 | CT State | 0.174 | 69 | Radio and Television Broadcasting Technology/Technician (10.0202, cert 1-2 yr) (2); Radio and Television Broadcasting Technology/Technician (10.0202, associate's) (2); Computer Programming, Specific Applications (11.0202, associate's) (2) |
| BYU | Doctoral | C4 | Baylor | 0.263 | 108 | Electrical and Computer Engineering (14.4701, doctorate (research)) (2); Exercise Science and Kinesiology (31.0505, doctorate (research)) (3); Conducting (50.0906, master's) (3) |
| Utah Valley | Master's | C2 | Kennesaw State | 0.138 | 55 | Public Relations, Advertising, and Applied Communication (09.0900, bachelor's) (3); Non-Profit/Public/Organizational Management (52.0206, cert 12 wk-1 yr) (3); Construction Management, General (52.2001, cert 12 wk-1 yr) (3) |
| NOVA | Associate's | C3 | Cuesta | 0.141 | 31 | Architectural Technology/Technician (04.0901, associate's) (3); Education, General (13.0101, cert 12 wk-1 yr) (3); Cooking and Related Culinary Arts, General (12.0500, cert 1-2 yr) (4) |
| Richmond | Baccalaureate | C1 | Bucknell | 0.211 | 27 | Italian Studies (05.0126, bachelor's) (5); Women's Studies (05.0207, bachelor's) (9); Multi-/Interdisciplinary Studies, Other (30.9999, bachelor's) (11) |
| U of Washington | Doctoral | C4 | Ohio State | 0.242 | 226 | Comparative and Laboratory Animal Medicine (01.8102, master's) (2); Women's Studies (05.0207, doctorate (research)) (2); Teaching English as a Second or Foreign Language/ESL Language Instructor (13.1401, bachelor's) (2) |
| NUC University | Master's | C2 | WGU | 0.104 | 16 | Network and System Administration/Administrator (11.1001, bachelor's) (3); Digital Marketing (52.1404, master's) (3); Educational Leadership and Administration, General (13.0401, postbacc cert) (4) |
| Fond du Lac | Tribal | C3 | Cuesta | 0.091 | 16 | Education, General (13.0101, cert 12 wk-1 yr) (3); Foods, Nutrition, and Wellness Studies, General (19.0501, associate's) (3); Sport and Fitness Administration/Management (31.0504, cert 12 wk-1 yr) (3) |
| WGU | Master's | C2 | U of Phoenix | 0.146 | 30 | Nursing Administration (51.3802, post-master's cert) (2); Data Modeling/Warehousing and Database Administration (11.0802, bachelor's) (3); Network and System Administration/Administrator (11.1001, bachelor's) (3) |
| LA Film School | Special focus 4-year | C1 | Midwestern Baptist | 0.039 | 2 | Communication, General (09.0100, bachelor's) (7); Graphic Design (50.0409, bachelor's) (10) |
| Ultimate Medical | Special focus 2-year | C3 | Fond du Lac | 0.059 | 3 | Nursing Assistant/Aide and Patient Care Assistant/Aide (51.3902, cert <12 wk) (4); Human Services, General (44.0000, associate's) (5); Health Services/Allied Health/Health Sciences, General (51.0000, associate's) (7) |
| APUS | Master's | C2 | SNHU | 0.133 | 39 | Accounting (52.0301, cert 12 wk-1 yr) (4); Education, General (13.0101, postbacc cert) (5); Accounting (52.0301, postbacc cert) (5) |
| Chamberlain | Special focus 4-year | C2 | Touro California | 0.111 | 3 | Family Practice Nurse/Nursing (51.3805, post-master's cert) (4); Physician Associate/Assistant (51.0912, master's) (9); Public Health, General (51.2201, master's) (17) |
| Escoffier | Special focus 2-year | C2 | NUC University | 0.039 | 4 | Baking and Pastry Arts/Baker/Pastry Chef (12.0501, cert 1-2 yr) (2); Cooking and Related Culinary Arts, General (12.0500, cert 1-2 yr) (4); Culinary Arts/Chef Training (12.0503, cert 1-2 yr) (4) |
| Jersey College | Special focus 2-year | C3 | Fond du Lac | 0.024 | 1 | Registered Nursing/Registered Nurse (51.3801, associate's) (11) |
| Touro California | Special focus 4-year | C2 | Chamberlain | 0.111 | 3 | Family Practice Nurse/Nursing (51.3805, post-master's cert) (4); Physician Associate/Assistant (51.0912, master's) (9); Public Health, General (51.2201, master's) (17) |
| U of Phoenix | Doctoral | C2 | SNHU | 0.172 | 43 | Project Management (52.0211, cert 12 wk-1 yr) (2); Corrections and Criminal Justice, Other (43.0199, associate's) (3); Health/Health Care Administration/Management (51.0701, post-master's cert) (3) |
| Kennesaw State | Doctoral | C1 | Cal State Fullerton | 0.213 | 52 | Human Services, General (44.0000, bachelor's) (4); Information Technology (11.0103, master's) (6); Computer Software Engineering (14.0903, master's) (6) |

## Cypher projection in Kuzu

- `projection-levels.cypher` (levels): 730 pairs returned, 730 expected, max difference 0.0e+00: match
- `projection-cip.cypher` (presence): 893 pairs returned, 893 expected, max difference 0.0e+00: match

## Checks

- levels: same seed, same partition: pass
- presence: same seed, same partition: pass
- completions: same seed, same partition: pass
- family: same seed, same partition: pass
- Cypher projection matches Python (levels): pass
- Cypher projection matches Python (presence): pass
- ARI of a partition with itself is 1: pass
- NMI of a partition with itself is 1: pass
