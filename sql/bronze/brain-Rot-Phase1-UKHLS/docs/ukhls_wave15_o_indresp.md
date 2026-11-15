# Source Contract: UKHLS Wave 15 — Individual Response

## 1. Source, License, Version, Format, and Codebook

| Field | Value |
|-------|-------|
| **Dataset** | Understanding Society: The UK Household Longitudinal Study (UKHLS) |
| **File** | `o_indresp.csv` |
| **File size** | 146,998,035 bytes (140.2 MB) |
| **SHA-256** | `456bd404d2e2ed0dd597c5ee028883ef800f09fb9c69f824aa6e875e632cc0bc` |
| **Wave** | 15 (prefix `o_`, collected ~2023-2024) |
| **Source** | UK Data Service — University of Essex, Institute for Social and Economic Research |
| **Study number** | SN 6614 |
| **License** | UK Data Service End User Licence (academic/research use) |
| **Format** | CSV, semicolon-delimited (`;`), UTF-8 encoding |
| **Codebook** | UKHLS Wave 15 questionnaire & variable guide (see [Understanding Society documentation](https://www.understandingsociety.ac.uk/documentation)) |
| **Version** | As downloaded; version embedded in data deposit |

## 2. File Structure

| Property | Value |
|----------|-------|
| **Total lines** | 14,870 (2 header rows + 14,868 data rows) |
| **Data rows** | 14,868 |
| **Columns (row 1 header)** | 3,483 |
| **Additional variables (row 2)** | 635 (derived vars, weights, occupation codes) |
| **Delimiter** | Semicolon (`;`) |
| **Quote character** | None observed |

> **⚠️ Dual-header anomaly**: Row 1 contains 3,483 column names. Row 2 contains
> 635 additional variable names positioned in columns 1–635. These row-2 names
> represent derived variables (`_dv`), survey weights (`_lw`, `_xw`), and
> occupation classification codes (`_cc`). The data values for both sets of
> variables start at row 3 (0-indexed). Bronze loads row 2 as-is into the
> row-1 column structure; a mapping view reconciles the two name sets.

## 3. What One Row Represents

Each row represents **one individual adult respondent** in one wave (Wave 15)
of the UKHLS panel survey. A person appears at most once per wave file.
The same person across waves is linked by `pidp`.

## 4. Column Names and Meanings

### 4.1 Row-1 Header Columns (3,483 total)

#### Identifiers & Design (33 columns)

| Column | SQL Type | Description |
|--------|----------|-------------|
| `pidp` | INT | Cross-wave person identifier (primary key) |
| `pid` | INT | Within-wave person identifier |
| `o_hidp` | INT | Household identifier for this wave |
| `o_pno` | INT | Person number within household |
| `o_hhorig` | INT | Household sample origin |
| `o_memorig` | INT | Individual sample origin |
| `o_psu` | INT | Primary sampling unit |
| `o_strata` | INT | Stratification variable |
| `o_sampst` | INT | Sample status |
| `o_lgcvsympnow1` | INT | Wave 15 variable |
| `o_lgcvsympnow23` | INT | Wave 15 variable |
| `o_lgcvsympnow24` | INT | Wave 15 variable |
| `o_lgcvsympnow25` | INT | Wave 15 variable |
| `o_lgcvsympnow3` | INT | Wave 15 variable |
| `o_lgcvsympnow4` | INT | Wave 15 variable |
| `o_lgcvsympnow5` | INT | Wave 15 variable |
| `o_lgcvsympnow6` | INT | Wave 15 variable |
| `o_lgcvsympnow7` | INT | Wave 15 variable |
| `o_lgcvsympnow8` | INT | Wave 15 variable |
| `o_lgcvsympnow9` | INT | Wave 15 variable |
| `o_lgcvsympnow10` | INT | Wave 15 variable |
| `o_lgcvsympnow12` | INT | Wave 15 variable |
| `o_lgcvsympnow13` | INT | Wave 15 variable |
| `o_lgcvsympnow14` | INT | Wave 15 variable |
| `o_lgcvsympnow15` | INT | Wave 15 variable |
| `o_lgcvsympnow16` | INT | Wave 15 variable |
| `o_lgcvsympnow17` | INT | Wave 15 variable |
| `o_lgcvsympnow18` | INT | Wave 15 variable |
| `o_lgcvsympnow19` | INT | Wave 15 variable |
| `o_lgcvsympnow20` | INT | Wave 15 variable |

*… and 3 more columns in this category.*

#### Demographics (32 columns)

| Column | SQL Type | Description |
|--------|----------|-------------|
| `o_sex` | INT | Sex (1=Male, 2=Female) |
| `o_dvage` | INT | Age at interview (derived) |
| `o_birthy` | INT | Birth year |
| `o_chkwebsex` | INT | Sex (1=Male, 2=Female) |
| `o_dcsex` | INT | Sex (1=Male, 2=Female) |
| `o_pbirthy` | INT | Birth year |
| `o_pdvage` | INT | Age at interview (derived) |
| `o_ukborn` | INT | Wave 15 variable |
| `o_citzn1` | INT | Wave 15 variable |
| `o_citzn2` | INT | Wave 15 variable |
| `o_citzn3` | INT | Wave 15 variable |
| `o_natid1` | INT | Wave 15 variable |
| `o_natid2` | INT | Wave 15 variable |
| `o_natid3` | INT | Wave 15 variable |
| `o_natid4` | INT | Wave 15 variable |
| `o_natid5` | INT | Wave 15 variable |
| `o_natid6` | INT | Wave 15 variable |
| `o_natid97` | INT | Wave 15 variable |
| `o_racel` | INT | Wave 15 variable |
| `o_racelo_code` | INT | Wave 15 variable |
| `o_racelt` | INT | Wave 15 variable |
| `o_racelwt` | INT | Wave 15 variable |
| `o_racelmt` | INT | Wave 15 variable |
| `o_racelat` | INT | Wave 15 variable |
| `o_racelbt` | INT | Wave 15 variable |
| `o_racelot_code` | INT | Wave 15 variable |
| `o_oprlg` | INT | Wave 15 variable |
| `o_oprlg0ni` | INT | Wave 15 variable |
| `o_oprlg0` | INT | Wave 15 variable |
| `o_oprlg1` | INT | Wave 15 variable |

*… and 2 more columns in this category.*

#### Health & Well-being (506 columns)

| Column | SQL Type | Description |
|--------|----------|-------------|
| `o_health` | INT | Self-assessed general health |
| `o_disdif1` | INT | Wave 15 variable |
| `o_disdif2` | INT | Wave 15 variable |
| `o_disdif3` | INT | Wave 15 variable |
| `o_disdif4` | INT | Wave 15 variable |
| `o_disdif5` | INT | Wave 15 variable |
| `o_disdif6` | INT | Wave 15 variable |
| `o_disdif7` | INT | Wave 15 variable |
| `o_disdif8` | INT | Wave 15 variable |
| `o_disdif9` | INT | Wave 15 variable |
| `o_disdif10` | INT | Wave 15 variable |
| `o_disdif11` | INT | Wave 15 variable |
| `o_disdif12` | INT | Wave 15 variable |
| `o_disdif96` | INT | Wave 15 variable |
| `o_dissev1` | INT | Wave 15 variable |
| `o_dissev2` | INT | Wave 15 variable |
| `o_dissev3` | INT | Wave 15 variable |
| `o_dissev4` | INT | Wave 15 variable |
| `o_dissev5` | INT | Wave 15 variable |
| `o_dissev6` | INT | Wave 15 variable |
| `o_dissev7` | INT | Wave 15 variable |
| `o_dissev8` | INT | Wave 15 variable |
| `o_dissev9` | INT | Wave 15 variable |
| `o_dissev10` | INT | Wave 15 variable |
| `o_dissev11` | INT | Wave 15 variable |
| `o_dissev12` | INT | Wave 15 variable |
| `o_mhcondn8` | INT | Wave 15 variable |
| `o_mhcondn9` | INT | Wave 15 variable |
| `o_mhcondn6` | INT | Wave 15 variable |
| `o_mhcondn19` | INT | Wave 15 variable |

*… and 476 more columns in this category.*

#### Employment & Income (42 columns)

| Column | SQL Type | Description |
|--------|----------|-------------|
| `o_alljbstat1` | INT | Current economic activity status |
| `o_alljbstat2` | INT | Current economic activity status |
| `o_alljbstat12` | INT | Current economic activity status |
| `o_alljbstat13` | INT | Current economic activity status |
| `o_alljbstat3` | INT | Current economic activity status |
| `o_alljbstat4` | INT | Current economic activity status |
| `o_alljbstat5` | INT | Current economic activity status |
| `o_alljbstat14` | INT | Current economic activity status |
| `o_alljbstat15` | INT | Current economic activity status |
| `o_alljbstat6` | INT | Current economic activity status |
| `o_alljbstat7` | INT | Current economic activity status |
| `o_alljbstat8` | INT | Current economic activity status |
| `o_alljbstat9` | INT | Current economic activity status |
| `o_alljbstat10` | INT | Current economic activity status |
| `o_alljbstat11` | INT | Current economic activity status |
| `o_alljbstat97` | INT | Current economic activity status |
| `o_jbstat` | INT | Current economic activity status |
| `o_caruse` | INT | Wave 15 variable |
| `o_drive` | INT | Wave 15 variable |
| `o_j1none` | INT | Wave 15 variable |
| `o_j1mnth` | INT | Wave 15 variable |
| `o_j1year` | INT | Wave 15 variable |
| `o_j1semp` | INT | Wave 15 variable |
| `o_j1boss` | INT | Wave 15 variable |
| `o_j1mngr` | INT | Wave 15 variable |
| `o_j1still` | INT | Wave 15 variable |
| `o_j1endmnth` | INT | Wave 15 variable |
| `o_j1endyear` | INT | Wave 15 variable |
| `o_trainany` | INT | Wave 15 variable |
| `o_trainn` | INT | Wave 15 variable |

*… and 12 more columns in this category.*

#### Education & Qualifications (94 columns)

| Column | SQL Type | Description |
|--------|----------|-------------|
| `o_higheduk` | INT | Wave 15 variable |
| `o_qfhighoth` | INT | Wave 15 variable |
| `o_qfhigh` | INT | Wave 15 variable |
| `o_alevel` | INT | Wave 15 variable |
| `o_higher` | INT | Wave 15 variable |
| `o_gcsechk` | INT | Wave 15 variable |
| `o_gcseatoceq` | INT | Wave 15 variable |
| `o_megcse` | INT | Wave 15 variable |
| `o_qfvocuk` | INT | Wave 15 variable |
| `o_qfvoc1` | INT | Wave 15 variable |
| `o_qfvoc2` | INT | Wave 15 variable |
| `o_qfvoc3` | INT | Wave 15 variable |
| `o_qfvoc4` | INT | Wave 15 variable |
| `o_qfvoc5` | INT | Wave 15 variable |
| `o_qfvoc6` | INT | Wave 15 variable |
| `o_qfvoc7` | INT | Wave 15 variable |
| `o_qfvoc8` | INT | Wave 15 variable |
| `o_qfvoc16` | INT | Wave 15 variable |
| `o_qfvoc11` | INT | Wave 15 variable |
| `o_qfvoc12` | INT | Wave 15 variable |
| `o_qfvoc13` | INT | Wave 15 variable |
| `o_qfvoc14` | INT | Wave 15 variable |
| `o_qfvoc15` | INT | Wave 15 variable |
| `o_qfvoc96` | INT | Wave 15 variable |
| `o_apprent1` | INT | Wave 15 variable |
| `o_apprent2` | INT | Wave 15 variable |
| `o_apprent3` | INT | Wave 15 variable |
| `o_apprent4` | INT | Wave 15 variable |
| `o_apprent5` | INT | Wave 15 variable |
| `o_apprent6` | INT | Wave 15 variable |

*… and 64 more columns in this category.*

#### Housing & Geography (9 columns)

| Column | SQL Type | Description |
|--------|----------|-------------|
| `o_mvever` | INT | Wave 15 variable |
| `o_lkmove` | INT | Wave 15 variable |
| `o_xpmove` | INT | Wave 15 variable |
| `o_xpmovy11` | INT | Wave 15 variable |
| `o_xpmovy12` | INT | Wave 15 variable |
| `o_xpmovy13` | INT | Wave 15 variable |
| `o_xpmovy14` | INT | Wave 15 variable |
| `o_xpmovy15` | INT | Wave 15 variable |
| `o_xpmovy197` | INT | Wave 15 variable |

#### Family & Relationships (36 columns)

| Column | SQL Type | Description |
|--------|----------|-------------|
| `o_mlstatchk` | INT | Wave 15 variable |
| `o_mlstat` | INT | Wave 15 variable |
| `o_cohab` | INT | Wave 15 variable |
| `o_cohabn` | INT | Wave 15 variable |
| `o_matlvnew1` | INT | Wave 15 variable |
| `o_matlvnew2` | INT | Wave 15 variable |
| `o_matlvnew3` | INT | Wave 15 variable |
| `o_matlvnew4` | INT | Wave 15 variable |
| `o_matlvnew5` | INT | Wave 15 variable |
| `o_matlvcode1` | INT | Wave 15 variable |
| `o_matlvcode2` | INT | Wave 15 variable |
| `o_matlvcode3` | INT | Wave 15 variable |
| `o_matlvcode4` | INT | Wave 15 variable |
| `o_livesp` | INT | Wave 15 variable |
| `o_mstatch1` | INT | Wave 15 variable |
| `o_divchk1` | INT | Wave 15 variable |
| `o_cmlstat1` | INT | Wave 15 variable |
| `o_mstatch2` | INT | Wave 15 variable |
| `o_divchk2` | INT | Wave 15 variable |
| `o_cmlstat2` | INT | Wave 15 variable |
| `o_mstatch3` | INT | Wave 15 variable |
| `o_divchk3` | INT | Wave 15 variable |
| `o_cmlstat3` | INT | Wave 15 variable |
| `o_mstatch4` | INT | Wave 15 variable |
| `o_divchk4` | INT | Wave 15 variable |
| `o_cmlstat4` | INT | Wave 15 variable |
| `o_matlvcod1` | INT | Wave 15 variable |
| `o_matlvstartm1` | INT | Wave 15 variable |
| `o_matlvstarty41` | INT | Wave 15 variable |
| `o_matlvcurrstat1` | INT | Wave 15 variable |

*… and 6 more columns in this category.*

#### Parenting & Children (176 columns)

| Column | SQL Type | Description |
|--------|----------|-------------|
| `o_nchunder16` | INT | Wave 15 variable |
| `o_nch5to15` | INT | Wave 15 variable |
| `o_nch10to15` | INT | Wave 15 variable |
| `o_nch10` | INT | Wave 15 variable |
| `o_nchresp` | INT | Wave 15 variable |
| `o_nch14resp` | INT | Wave 15 variable |
| `o_nch415resp` | INT | Wave 15 variable |
| `o_nch3resp` | INT | Wave 15 variable |
| `o_nch5resp` | INT | Wave 15 variable |
| `o_nch8resp` | INT | Wave 15 variable |
| `o_respchild1` | INT | Wave 15 variable |
| `o_respchild2` | INT | Wave 15 variable |
| `o_respchild3` | INT | Wave 15 variable |
| `o_respchild4` | INT | Wave 15 variable |
| `o_respchild5` | INT | Wave 15 variable |
| `o_respchild6` | INT | Wave 15 variable |
| `o_respchild7` | INT | Wave 15 variable |
| `o_respchild8` | INT | Wave 15 variable |
| `o_respchild9` | INT | Wave 15 variable |
| `o_respchild10` | INT | Wave 15 variable |
| `o_respchild11` | INT | Wave 15 variable |
| `o_respchild12` | INT | Wave 15 variable |
| `o_respchild13` | INT | Wave 15 variable |
| `o_respchild14` | INT | Wave 15 variable |
| `o_respchild15` | INT | Wave 15 variable |
| `o_respchild16` | INT | Wave 15 variable |
| `o_nadoptch` | INT | Wave 15 variable |
| `o_nnatch` | INT | Wave 15 variable |
| `o_nstepch` | INT | Wave 15 variable |
| `o_sibling` | INT | Wave 15 variable |

*… and 146 more columns in this category.*

#### Attitudes & Social (37 columns)

| Column | SQL Type | Description |
|--------|----------|-------------|
| `o_ocimpa` | INT | Wave 15 variable |
| `o_ocimpb` | INT | Wave 15 variable |
| `o_ocimpe` | INT | Wave 15 variable |
| `o_ocimpf` | INT | Wave 15 variable |
| `o_ocimpi` | INT | Wave 15 variable |
| `o_ocimpk` | INT | Wave 15 variable |
| `o_ocimpl` | INT | Wave 15 variable |
| `o_futra` | INT | Wave 15 variable |
| `o_futrb` | INT | Wave 15 variable |
| `o_futrc` | INT | Wave 15 variable |
| `o_futrd` | INT | Wave 15 variable |
| `o_futre` | INT | Wave 15 variable |
| `o_futrf` | INT | Wave 15 variable |
| `o_futrg` | INT | Wave 15 variable |
| `o_futrh` | INT | Wave 15 variable |
| `o_futri` | INT | Wave 15 variable |
| `o_futrj` | INT | Wave 15 variable |
| `o_futrk` | INT | Wave 15 variable |
| `o_futrl` | INT | Wave 15 variable |
| `o_paju` | INT | Wave 15 variable |
| `o_maju` | INT | Wave 15 variable |
| `o_lvag16` | INT | Wave 15 variable |
| `o_agelh` | INT | Wave 15 variable |
| `o_lvag14` | INT | Wave 15 variable |
| `o_servuse1` | INT | Wave 15 variable |
| `o_servuse2` | INT | Wave 15 variable |
| `o_servuse3` | INT | Wave 15 variable |
| `o_servuse4` | INT | Wave 15 variable |
| `o_servuse5` | INT | Wave 15 variable |
| `o_servuse6` | INT | Wave 15 variable |

*… and 7 more columns in this category.*

#### Survey Administration (44 columns)

| Column | SQL Type | Description |
|--------|----------|-------------|
| `o_month` | INT | Interview month |
| `o_quarter` | INT | Interview quarter |
| `o_ivfio` | INT | Wave 15 variable |
| `o_ioutcome` | INT | Wave 15 variable |
| `o_chkwebdoby` | INT | Wave 15 variable |
| `o_chkrespweb1` | INT | Wave 15 variable |
| `o_chkrespweb5` | INT | Wave 15 variable |
| `o_chkrespweb2` | INT | Wave 15 variable |
| `o_chkrespweb3` | INT | Wave 15 variable |
| `o_chkrespweb4` | INT | Wave 15 variable |
| `o_chkwebtitle` | INT | Wave 15 variable |
| `o_gridcompletedby1` | INT | Wave 15 variable |
| `o_gridcompletedby2` | INT | Wave 15 variable |
| `o_gridcompletedby3` | INT | Wave 15 variable |
| `o_gridcompletedby4` | INT | Wave 15 variable |
| `o_gridcompletedby5` | INT | Wave 15 variable |
| `o_gridcompletedby6` | INT | Wave 15 variable |
| `o_gridcompletedby7` | INT | Wave 15 variable |
| `o_gridcompletedby8` | INT | Wave 15 variable |
| `o_gridcompletedby9` | INT | Wave 15 variable |
| `o_gridcompletedby10` | INT | Wave 15 variable |
| `o_gridcompletedby11` | INT | Wave 15 variable |
| `o_gridcompletedby12` | INT | Wave 15 variable |
| `o_gridcompletedby13` | INT | Wave 15 variable |
| `o_gridcompletedby14` | INT | Wave 15 variable |
| `o_gridcompletedby15` | INT | Wave 15 variable |
| `o_gridcompletedby16` | INT | Wave 15 variable |
| `o_istrtdathh` | INT | Wave 15 variable |
| `o_istrtdatmm` | INT | Wave 15 variable |
| `o_istrtdatss` | INT | Wave 15 variable |

*… and 14 more columns in this category.*

#### Other (2474 columns)

| Column | SQL Type | Description |
|--------|----------|-------------|
| `o_nunder16abs` | INT | Wave 15 variable |
| `o_n1619abs` | INT | Wave 15 variable |
| `o_adoptchonly` | INT | Wave 15 variable |
| `o_newparentother` | INT | Wave 15 variable |
| `o_newparentsall` | INT | Wave 15 variable |
| `o_hgbiochm1` | INT | Wave 15 variable |
| `o_hgbiochm2` | INT | Wave 15 variable |
| `o_hgbiochm3` | INT | Wave 15 variable |
| `o_hgbiochm4` | INT | Wave 15 variable |
| `o_hgbiochm5` | INT | Wave 15 variable |
| `o_hgbiochm6` | INT | Wave 15 variable |
| `o_hgbiochm7` | INT | Wave 15 variable |
| `o_hgbiochm8` | INT | Wave 15 variable |
| `o_hgbiochm9` | INT | Wave 15 variable |
| `o_hgbiochm10` | INT | Wave 15 variable |
| `o_hgbiochm11` | INT | Wave 15 variable |
| `o_hgbiochm12` | INT | Wave 15 variable |
| `o_hgbiochm13` | INT | Wave 15 variable |
| `o_hgbiochm14` | INT | Wave 15 variable |
| `o_hgbiochm15` | INT | Wave 15 variable |
| `o_hgbiochm16` | INT | Wave 15 variable |
| `o_hgbiochf1` | INT | Wave 15 variable |
| `o_hgbiochf2` | INT | Wave 15 variable |
| `o_hgbiochf3` | INT | Wave 15 variable |
| `o_hgbiochf4` | INT | Wave 15 variable |
| `o_hgbiochf5` | INT | Wave 15 variable |
| `o_hgbiochf6` | INT | Wave 15 variable |
| `o_hgbiochf7` | INT | Wave 15 variable |
| `o_hgbiochf8` | INT | Wave 15 variable |
| `o_hgbiochf9` | INT | Wave 15 variable |

*… and 2444 more columns in this category.*

### 4.2 Row-2 Additional Variables (635 total)

These variable names appear in row 2 of the CSV. They occupy the same
positional columns as row-1 headers but represent different variables
(derived values, weights, classification codes).

| Position | Row-1 Header | Row-2 Variable | Category |
|----------|-------------|----------------|----------|
| 1 | `pid` | `o_prevhcondno1` | Health (parent) |
| 2 | `o_hidp` | `o_hospcp1` | Health (parent) |
| 3 | `o_pno` | `o_hospdcp1` | Health (parent) |
| 4 | `o_hhorig` | `o_hcondp1` | Health (parent) |
| 5 | `o_memorig` | `o_prevhcondno3` | Health (parent) |
| 6 | `o_psu` | `o_hospcp3` | Health (parent) |
| 7 | `o_strata` | `o_hospdcp3` | Health (parent) |
| 8 | `o_sampst` | `o_hcondp3` | Health (parent) |
| 9 | `o_month` | `o_prevhcondno4` | Health (parent) |
| 10 | `o_quarter` | `o_hospcp4` | Health (parent) |
| 11 | `o_ivfio` | `o_hospdcp4` | Health (parent) |
| 12 | `o_ioutcome` | `o_hcondp4` | Health (parent) |
| 13 | `o_sex` | `o_prevhcondno5` | Health (parent) |
| 14 | `o_dvage` | `o_hospcp5` | Health (parent) |
| 15 | `o_birthy` | `o_hospdcp5` | Health (parent) |
| 16 | `o_chkwebdoby` | `o_hcondp5` | Health (parent) |
| 17 | `o_chkrespweb1` | `o_prevhcondno8` | Health (parent) |
| 18 | `o_chkrespweb5` | `o_hospcp8` | Health (parent) |
| 19 | `o_chkrespweb2` | `o_hospdcp8` | Health (parent) |
| 20 | `o_chkrespweb3` | `o_hcondp8` | Health (parent) |
| 21 | `o_chkrespweb4` | `o_prevhcondno10` | Health (parent) |
| 22 | `o_chkwebtitle` | `o_hospcp10` | Health (parent) |
| 23 | `o_chkwebsex` | `o_hospdcp10` | Health (parent) |
| 24 | `o_nchunder16` | `o_hcondp10` | Health (parent) |
| 25 | `o_nch5to15` | `o_prevhcondno11` | Health (parent) |
| 26 | `o_nch10to15` | `o_hospcp11` | Health (parent) |
| 27 | `o_nch10` | `o_hospdcp11` | Health (parent) |
| 28 | `o_nunder16abs` | `o_hcondp11` | Health (parent) |
| 29 | `o_n1619abs` | `o_prevhcondno12` | Health (parent) |
| 30 | `o_nchresp` | `o_hospcp12` | Health (parent) |
| 31 | `o_nch14resp` | `o_hospdcp12` | Health (parent) |
| 32 | `o_nch415resp` | `o_hcondp12` | Health (parent) |
| 33 | `o_nch3resp` | `o_prevhcondno15` | Health (parent) |
| 34 | `o_nch5resp` | `o_hospcp15` | Health (parent) |
| 35 | `o_nch8resp` | `o_hospdcp15` | Health (parent) |
| 36 | `o_respchild1` | `o_hcondp15` | Health (parent) |
| 37 | `o_respchild2` | `o_prevhcondno16` | Health (parent) |
| 38 | `o_respchild3` | `o_hospcp16` | Health (parent) |
| 39 | `o_respchild4` | `o_hospdcp16` | Health (parent) |
| 40 | `o_respchild5` | `o_hcondp16` | Health (parent) |
| 41 | `o_respchild6` | `o_prevhcondno19` | Health (parent) |
| 42 | `o_respchild7` | `o_hospcp19` | Health (parent) |
| 43 | `o_respchild8` | `o_hospdcp19` | Health (parent) |
| 44 | `o_respchild9` | `o_hcondp19` | Health (parent) |
| 45 | `o_respchild10` | `o_prevhcondno21` | Health (parent) |
| 46 | `o_respchild11` | `o_hospcp21` | Health (parent) |
| 47 | `o_respchild12` | `o_hospdcp21` | Health (parent) |
| 48 | `o_respchild13` | `o_hcondp21` | Health (parent) |
| 49 | `o_respchild14` | `o_prevhcondno23` | Health (parent) |
| 50 | `o_respchild15` | `o_hospcp23` | Health (parent) |
| 51 | `o_respchild16` | `o_hospdcp23` | Health (parent) |
| 52 | `o_nadoptch` | `o_hcondp23` | Health (parent) |
| 53 | `o_adoptchonly` | `o_prevhcondno24` | Health (parent) |
| 54 | `o_nnatch` | `o_hospcp24` | Health (parent) |
| 55 | `o_nstepch` | `o_hospdcp24` | Health (parent) |
| 56 | `o_sibling` | `o_hcondp24` | Health (parent) |
| 57 | `o_pwcu18abs1` | `o_prevhcondno26` | Health (parent) |
| 58 | `o_pwcu18abs2` | `o_hospcp26` | Health (parent) |
| 59 | `o_pwcu18abs3` | `o_hospdcp26` | Health (parent) |
| 60 | `o_pwcu18abs4` | `o_hcondp26` | Health (parent) |
| 61 | `o_pwcu18abs5` | `o_prevhcondno27` | Health (parent) |
| 62 | `o_pwcu18abs6` | `o_hospcp27` | Health (parent) |
| 63 | `o_pwcu18abs7` | `o_hospdcp27` | Health (parent) |
| 64 | `o_pwcu18abs8` | `o_hcondp27` | Health (parent) |
| 65 | `o_pwcu18abs9` | `o_prevhcondno28` | Health (parent) |
| 66 | `o_pwcu18abs10` | `o_hospcp28` | Health (parent) |
| 67 | `o_pwcu18abs11` | `o_hospdcp28` | Health (parent) |
| 68 | `o_pwcu18abs12` | `o_hcondp28` | Health (parent) |
| 69 | `o_pwcu18abs13` | `o_prevhcondno29` | Health (parent) |
| 70 | `o_pwcu18abs14` | `o_hospcp29` | Health (parent) |
| 71 | `o_pwcu18abs15` | `o_hospdcp29` | Health (parent) |
| 72 | `o_pwcu18abs16` | `o_hcondp29` | Health (parent) |
| 73 | `o_pwcu131` | `o_prevhcondno30` | Health (parent) |
| 74 | `o_pwcu132` | `o_hospcp30` | Health (parent) |
| 75 | `o_pwcu133` | `o_hospdcp30` | Health (parent) |
| 76 | `o_pwcu134` | `o_hcondp30` | Health (parent) |
| 77 | `o_pwcu135` | `o_prevhcondno31` | Health (parent) |
| 78 | `o_pwcu136` | `o_hospcp31` | Health (parent) |
| 79 | `o_pwcu137` | `o_hospdcp31` | Health (parent) |
| 80 | `o_pwcu138` | `o_hcondp31` | Health (parent) |
| 81 | `o_pwcu139` | `o_prevhcondno33` | Health (parent) |
| 82 | `o_pwcu1310` | `o_hospcp33` | Health (parent) |
| 83 | `o_pwcu1311` | `o_hospdcp33` | Health (parent) |
| 84 | `o_pwcu1312` | `o_hcondp33` | Health (parent) |
| 85 | `o_pwcu1313` | `o_prevhcondno34` | Health (parent) |
| 86 | `o_pwcu1314` | `o_hospcp34` | Health (parent) |
| 87 | `o_pwcu1315` | `o_hospdcp34` | Health (parent) |
| 88 | `o_pwcu1316` | `o_hcondp34` | Health (parent) |
| 89 | `o_pwc10151` | `o_prevhcondno35` | Health (parent) |
| 90 | `o_pwc10152` | `o_hospcp35` | Health (parent) |
| 91 | `o_pwc10153` | `o_hospdcp35` | Health (parent) |
| 92 | `o_pwc10154` | `o_hcondp35` | Health (parent) |
| 93 | `o_pwc10155` | `o_prevhcondno38` | Health (parent) |
| 94 | `o_pwc10156` | `o_hospcp38` | Health (parent) |
| 95 | `o_pwc10157` | `o_hospdcp38` | Health (parent) |
| 96 | `o_pwc10158` | `o_hcondp38` | Health (parent) |
| 97 | `o_pwc10159` | `o_prevhcondno39` | Health (parent) |
| 98 | `o_pwc101510` | `o_hospcp39` | Health (parent) |
| 99 | `o_pwc101511` | `o_hospdcp39` | Health (parent) |
| 100 | `o_pwc101512` | `o_hcondp39` | Health (parent) |
| 101 | `o_pwc101513` | `o_prevhcondno40` | Health (parent) |
| 102 | `o_pwc101514` | `o_hospcp40` | Health (parent) |
| 103 | `o_pwc101515` | `o_hospdcp40` | Health (parent) |
| 104 | `o_pwc101516` | `o_hcondp40` | Health (parent) |
| 105 | `o_nch1015resp` | `o_prevhcondno41` | Health (parent) |
| 106 | `o_newparentother` | `o_hospcp41` | Health (parent) |
| 107 | `o_newparentsall` | `o_hospdcp41` | Health (parent) |
| 108 | `o_pwcu16abs1` | `o_hcondp41` | Health (parent) |
| 109 | `o_pwcu16abs2` | `o_prevhcondno42` | Health (parent) |
| 110 | `o_pwcu16abs3` | `o_hospcp42` | Health (parent) |
| 111 | `o_pwcu16abs4` | `o_hospdcp42` | Health (parent) |
| 112 | `o_pwcu16abs5` | `o_hcondp42` | Health (parent) |
| 113 | `o_pwcu16abs6` | `o_prevhcondno66` | Health (parent) |
| 114 | `o_pwcu16abs7` | `o_hospcp66` | Health (parent) |
| 115 | `o_pwcu16abs8` | `o_hospdcp66` | Health (parent) |
| 116 | `o_pwcu16abs9` | `o_hcondp66` | Health (parent) |
| 117 | `o_pwcu16abs10` | `o_prevhcondno67` | Health (parent) |
| 118 | `o_pwcu16abs11` | `o_hospcp67` | Health (parent) |
| 119 | `o_pwcu16abs12` | `o_hospdcp67` | Health (parent) |
| 120 | `o_pwcu16abs13` | `o_hcondp67` | Health (parent) |
| 121 | `o_pwcu16abs14` | `o_prevhcondno68` | Health (parent) |
| 122 | `o_pwcu16abs15` | `o_hospcp68` | Health (parent) |
| 123 | `o_pwcu16abs16` | `o_hospdcp68` | Health (parent) |
| 124 | `o_gridcompletedby1` | `o_hcondp68` | Health (parent) |
| 125 | `o_gridcompletedby2` | `o_prevhcondno69` | Health (parent) |
| 126 | `o_gridcompletedby3` | `o_hospcp69` | Health (parent) |
| 127 | `o_gridcompletedby4` | `o_hospdcp69` | Health (parent) |
| 128 | `o_gridcompletedby5` | `o_hcondp69` | Health (parent) |
| 129 | `o_gridcompletedby6` | `o_prevhcondno70` | Health (parent) |
| 130 | `o_gridcompletedby7` | `o_hospcp70` | Health (parent) |
| 131 | `o_gridcompletedby8` | `o_hospdcp70` | Health (parent) |
| 132 | `o_gridcompletedby9` | `o_hcondp70` | Health (parent) |
| 133 | `o_gridcompletedby10` | `o_prevhcondno72` | Health (parent) |
| 134 | `o_gridcompletedby11` | `o_hospcp72` | Health (parent) |
| 135 | `o_gridcompletedby12` | `o_hospdcp72` | Health (parent) |
| 136 | `o_gridcompletedby13` | `o_hcondp72` | Health (parent) |
| 137 | `o_gridcompletedby14` | `o_prevhcondno73` | Health (parent) |
| 138 | `o_gridcompletedby15` | `o_hospcp73` | Health (parent) |
| 139 | `o_gridcompletedby16` | `o_hospdcp73` | Health (parent) |
| 140 | `o_chdevask` | `o_hcondp73` | Health (parent) |
| 141 | `o_pstyask` | `o_prevhcondno74` | Health (parent) |
| 142 | `o_hgbiochm1` | `o_hospcp74` | Health (parent) |
| 143 | `o_hgbiochm2` | `o_hospdcp74` | Health (parent) |
| 144 | `o_hgbiochm3` | `o_hcondp74` | Health (parent) |
| 145 | `o_hgbiochm4` | `o_prevhcondno75` | Health (parent) |
| 146 | `o_hgbiochm5` | `o_hospcp75` | Health (parent) |
| 147 | `o_hgbiochm6` | `o_hospdcp75` | Health (parent) |
| 148 | `o_hgbiochm7` | `o_hcondp75` | Health (parent) |
| 149 | `o_hgbiochm8` | `o_prevhcondno78` | Health (parent) |
| 150 | `o_hgbiochm9` | `o_hospcp78` | Health (parent) |
| 151 | `o_hgbiochm10` | `o_hospdcp78` | Health (parent) |
| 152 | `o_hgbiochm11` | `o_hcondp78` | Health (parent) |
| 153 | `o_hgbiochm12` | `o_prevhcondno79` | Health (parent) |
| 154 | `o_hgbiochm13` | `o_hospcp79` | Health (parent) |
| 155 | `o_hgbiochm14` | `o_hospdcp79` | Health (parent) |
| 156 | `o_hgbiochm15` | `o_hcondp79` | Health (parent) |
| 157 | `o_hgbiochm16` | `o_prevhcondno80` | Health (parent) |
| 158 | `o_hgbiochf1` | `o_hospcp80` | Health (parent) |
| 159 | `o_hgbiochf2` | `o_hospdcp80` | Health (parent) |
| 160 | `o_hgbiochf3` | `o_hcondp80` | Health (parent) |
| 161 | `o_hgbiochf4` | `o_prevhcondno81` | Health (parent) |
| 162 | `o_hgbiochf5` | `o_hospcp81` | Health (parent) |
| 163 | `o_hgbiochf6` | `o_hospdcp81` | Health (parent) |
| 164 | `o_hgbiochf7` | `o_hcondp81` | Health (parent) |
| 165 | `o_hgbiochf8` | `o_prevhcondno82` | Health (parent) |
| 166 | `o_hgbiochf9` | `o_hospcp82` | Health (parent) |
| 167 | `o_hgbiochf10` | `o_hospdcp82` | Health (parent) |
| 168 | `o_hgbiochf11` | `o_hcondp82` | Health (parent) |
| 169 | `o_hgbiochf12` | `o_prevhcondno83` | Health (parent) |
| 170 | `o_hgbiochf13` | `o_hospcp83` | Health (parent) |
| 171 | `o_hgbiochf14` | `o_hospdcp83` | Health (parent) |
| 172 | `o_hgbiochf15` | `o_hcondp83` | Health (parent) |
| 173 | `o_hgbiochf16` | `o_prevhcondno84` | Health (parent) |
| 174 | `o_istrtdathh` | `o_hospcp84` | Health (parent) |
| 175 | `o_istrtdatmm` | `o_hospdcp84` | Health (parent) |
| 176 | `o_istrtdatss` | `o_hcondp84` | Health (parent) |
| 177 | `o_istrtdaty` | `o_prevhcondno86` | Health (parent) |
| 178 | `o_istrtdatm` | `o_hospcp86` | Health (parent) |
| 179 | `o_istrtdatd` | `o_hospdcp86` | Health (parent) |
| 180 | `o_lieng` | `o_hcondp86` | Health (parent) |
| 181 | `o_litrans` | `o_prevhcondno87` | Health (parent) |
| 182 | `o_liwho` | `o_hospcp87` | Health (parent) |
| 183 | `o_lihow` | `o_hospdcp87` | Health (parent) |
| 184 | `o_neintro` | `o_hcondp87` | Health (parent) |
| 185 | `o_chkresp1` | `o_prevhcondno88` | Health (parent) |
| 186 | `o_chkresp5` | `o_hospcp88` | Health (parent) |
| 187 | `o_chkresp2` | `o_hospdcp88` | Health (parent) |
| 188 | `o_chkresp3` | `o_hcondp88` | Health (parent) |
| 189 | `o_chkresp4` | `o_prevhcondno89` | Health (parent) |
| 190 | `o_dctitle` | `o_hospcp89` | Health (parent) |
| 191 | `o_dcdoby` | `o_hospdcp89` | Health (parent) |
| 192 | `o_dcsex` | `o_hcondp89` | Health (parent) |
| 193 | `o_pbirthy` | `o_spleenoutp` | Other |
| 194 | `o_pdvage` | `o_prevhcondno71` | Health (parent) |
| 195 | `o_pctitle` | `o_hcondp71` | Health (parent) |
| 196 | `o_mvever` | `o_hospcp71` | Health (parent) |
| 197 | `o_mvmnth` | `o_hospdcp71` | Health (parent) |
| 198 | `o_mvyr` | `o_opserv1` | Other |
| 199 | `o_lkmove` | `o_srvynot1` | Other |
| 200 | `o_xpmove` | `o_opserv2` | Other |
| 201 | `o_xpmovy11` | `o_srvynot2` | Other |
| 202 | `o_xpmovy12` | `o_opserv3` | Other |
| 203 | `o_xpmovy13` | `o_srvynot3` | Other |
| 204 | `o_xpmovy14` | `o_opserv4` | Other |
| 205 | `o_xpmovy15` | `o_srvynot4` | Other |
| 206 | `o_xpmovy197` | `o_opserv5` | Other |
| 207 | `o_xpmvfam` | `o_srvynot5` | Other |
| 208 | `o_xpmvedu` | `o_opserv6` | Other |
| 209 | `o_xpmvemp` | `o_srvynot6` | Other |
| 210 | `o_xpmvhou` | `o_opserv7` | Other |
| 211 | `o_xpmvare` | `o_srvynot7` | Other |
| 212 | `o_xpabr` | `o_opserv8` | Other |
| 213 | `o_xpmvwhn` | `o_srvynot8` | Other |
| 214 | `o_xpmvmnth` | `o_opserv9` | Other |
| 215 | `o_xpmvyr` | `o_srvynot9` | Other |
| 216 | `o_xpmvwhr` | `o_opserv10` | Other |
| 217 | `o_xpcnt` | `o_srvynot10` | Other |
| 218 | `o_alljbstat1` | `o_trwho1` | Other |
| 219 | `o_alljbstat2` | `o_traindays1` | Other |
| 220 | `o_alljbstat12` | `o_trainhrs1` | Other |
| 221 | `o_alljbstat13` | `o_trainend1` | Other |
| 222 | `o_alljbstat3` | `o_trainpurp11` | Other |
| 223 | `o_alljbstat4` | `o_trainpurp21` | Other |
| 224 | `o_alljbstat5` | `o_trainpurp31` | Other |
| 225 | `o_alljbstat14` | `o_trainpurp41` | Other |
| 226 | `o_alljbstat15` | `o_trainpurp51` | Other |
| 227 | `o_alljbstat6` | `o_trainpurp61` | Other |
| 228 | `o_alljbstat7` | `o_trainpurp71` | Other |
| 229 | `o_alljbstat8` | `o_trainqual1` | Other |
| 230 | `o_alljbstat9` | `o_trwho2` | Other |
| 231 | `o_alljbstat10` | `o_traindays2` | Other |
| 232 | `o_alljbstat11` | `o_trainhrs2` | Other |
| 233 | `o_alljbstat97` | `o_trainend2` | Other |
| 234 | `o_jbstat` | `o_trainpurp12` | Other |
| 235 | `o_mlstatchk` | `o_trainpurp22` | Other |
| 236 | `o_mlstat` | `o_trainpurp32` | Other |
| 237 | `o_caruse` | `o_trainpurp42` | Other |
| 238 | `o_drive` | `o_trainpurp52` | Other |
| 239 | `o_mobuse` | `o_trainpurp62` | Other |
| 240 | `o_smartmob` | `o_trainpurp72` | Other |
| 241 | `o_mobcomp` | `o_trainqual2` | Other |
| 242 | `o_netpusenew` | `o_trwho3` | Other |
| 243 | `o_ukborn` | `o_traindays3` | Other |
| 244 | `o_plbornc` | `o_trainhrs3` | Other |
| 245 | `o_yr2uk4` | `o_trainend3` | Other |
| 246 | `o_mreason1` | `o_trainpurp13` | Other |
| 247 | `o_mreason2` | `o_trainpurp23` | Other |
| 248 | `o_mreason3` | `o_trainpurp33` | Other |
| 249 | `o_mreason4` | `o_trainpurp43` | Other |
| 250 | `o_mreason5` | `o_trainpurp53` | Other |
| 251 | `o_mreason6` | `o_trainpurp63` | Other |
| 252 | `o_mreason7` | `o_trainpurp73` | Other |
| 253 | `o_mreason97` | `o_trainqual3` | Other |
| 254 | `o_citzn1` | `o_discrimgrdo_code` | Other |
| 255 | `o_citzn2` | `o_hednto_code` | Other |
| 256 | `o_citzn3` | `o_jbendoth_code` | Other |
| 257 | `o_higheduk` | `o_lgcvsympnowo_code` | Other |
| 258 | `o_qfhighoth` | `o_mreasono_code` | Other |
| 259 | `o_cntryqual` | `o_ncrreason_code` | Other |
| 260 | `o_qfhigh` | `o_ncrrylatcho_code` | Other |
| 261 | `o_highdegr` | `o_ncrrylatco_code` | Other |
| 262 | `o_alevel` | `o_ncrrylato_code` | Other |
| 263 | `o_higher` | `o_ncrrylatpo_code` | Other |
| 264 | `o_nat5equiv` | `o_nxtendoth_code` | Other |
| 265 | `o_cse1` | `o_sccohadvo_code` | Other |
| 266 | `o_gcsechk` | `o_sccohxpm1o_code` | Other |
| 267 | `o_gcseatoceq` | `o_scdisadvo_code` | Other |
| 268 | `o_megcse` | `o_stendoth_code` | Other |
| 269 | `o_qfvocuk` | `o_xpmvoth_code` | Other |
| 270 | `o_qfvoc1` | `o_doneproxy` | Other |
| 271 | `o_qfvoc2` | `o_iproxy` | Other |
| 272 | `o_qfvoc3` | `o_plieng` | Other |
| 273 | `o_qfvoc4` | `o_plitrans` | Other |
| 274 | `o_qfvoc5` | `o_prel` | Other |
| 275 | `o_qfvoc6` | `o_preason` | Other |
| 276 | `o_qfvoc7` | `o_pripn` | Other |
| 277 | `o_qfvoc8` | `o_lprnt` | Other |
| 278 | `o_qfvoc16` | `o_lnprnt` | Other |
| 279 | `o_qfvoc11` | `o_ch1by4` | Other |
| 280 | `o_qfvoc12` | `o_qualoc` | Other |
| 281 | `o_qfvoc13` | `o_qfvoc9` | Other |
| 282 | `o_qfvoc14` | `o_qfvoc10` | Other |
| 283 | `o_qfvoc15` | `o_sf1` | Other |
| 284 | `o_qfvoc96` | `o_pjulk4wk` | Other |
| 285 | `o_apprent1` | `o_pjbptft` | Other |
| 286 | `o_apprent2` | `o_pjsptft` | Other |
| 287 | `o_apprent3` | `o_prearn` | Other |
| 288 | `o_apprent4` | `o_prearnw_w15` | Other |
| 289 | `o_apprent5` | `o_prearna_w15` | Other |
| 290 | `o_apprent6` | `o_pbnft1` | Other |
| 291 | `o_rsaocr1` | `o_pbnft2` | Other |
| 292 | `o_rsaocr2` | `o_pbnft13` | Other |
| 293 | `o_rsaocr3` | `o_pbnft3` | Other |
| 294 | `o_rsaocr4` | `o_pbnft16` | Other |
| 295 | `o_citygld1` | `o_pbnft14` | Other |
| 296 | `o_citygld2` | `o_pbnft17` | Other |
| 297 | `o_citygld3` | `o_pbnft15` | Other |
| 298 | `o_citygld4` | `o_pbnft18` | Other |
| 299 | `o_gnsvq1` | `o_pbnft4` | Other |
| 300 | `o_gnsvq2` | `o_pbnft5` | Other |
| 301 | `o_gnsvq3` | `o_pbnft6` | Other |
| 302 | `o_nsvq1` | `o_pbnft7` | Other |
| 303 | `o_nsvq2` | `o_pbnft8` | Other |
| 304 | `o_nsvq3` | `o_pbnft9` | Other |
| 305 | `o_nsvq4` | `o_pbnft11` | Other |
| 306 | `o_nsvq5` | `o_pbnft12` | Other |
| 307 | `o_nsvq6` | `o_pbnft19` | Other |
| 308 | `o_btec1` | `o_pbnft10` | Other |
| 309 | `o_btec2` | `o_pbnft96` | Other |
| 310 | `o_btec3` | `o_netuse` | Other |
| 311 | `o_btec4` | `o_prfitb` | Other |
| 312 | `o_scotvec1` | `o_prfitbw_w15` | Other |
| 313 | `o_scotvec2` | `o_prfitba_w15` | Other |
| 314 | `o_scotvec3` | `o_ivprsnt` | Other |
| 315 | `o_scotvec4` | `o_ivlieng` | Other |
| 316 | `o_scotvec5` | `o_ivlitrans` | Other |
| 317 | `o_qfvocnonuk` | `o_ivliwho` | Other |
| 318 | `o_school_cawi` | `o_ivlibal` | Other |
| 319 | `o_school` | `o_wivprsnt` | Other |
| 320 | `o_scend` | `o_hgpart` | Other |
| 321 | `o_schlloc` | `o_hgbiom` | Other |
| 322 | `o_schok` | `o_hgbiof` | Other |
| 323 | `o_fenow_cawi` | `o_hgadoptm` | Other |
| 324 | `o_fenow` | `o_hgadoptf` | Other |
| 325 | `o_feend` | `o_respm16` | Other |
| 326 | `o_j1none` | `o_respf16` | Other |
| 327 | `o_j1mnth` | `o_owedincent` | Other |
| 328 | `o_j1year` | `o_consentsms` | Other |
| 329 | `o_j1semp` | `o_detincb` | Other |
| 330 | `o_j1boss` | `o_detincothr1` | Other |
| 331 | `o_j1mngr` | `o_detincothr2` | Other |
| 332 | `o_j1still` | `o_detincothr3` | Other |
| 333 | `o_j1endmnth` | `o_detincothr4` | Other |
| 334 | `o_j1endyear` | `o_hasemail` | Other |
| 335 | `o_edtype` | `o_othcont` | Other |
| 336 | `o_edasp` | `o_ctconsconf1` | Other |
| 337 | `o_lvschdo` | `o_ctconsconf2` | Other |
| 338 | `o_ahvwell` | `o_ctconsconf3` | Other |
| 339 | `o_hedlik` | `o_ctconsconf4` | Other |
| 340 | `o_hednt` | `o_ctconsconf5` | Other |
| 341 | `o_lvhm` | `o_ctconsconf6` | Other |
| 342 | `o_ocimpa` | `o_ctconsconf7` | Other |
| 343 | `o_ocimpb` | `o_ctconsconf8` | Other |
| 344 | `o_ocimpe` | `o_ctconsconf95` | Other |
| 345 | `o_ocimpf` | `o_ctrel` | Other |
| 346 | `o_ocimpi` | `o_origadd` | Other |
| 347 | `o_ocimpk` | `o_ideviceused` | Other |
| 348 | `o_ocimpl` | `o_indmode` | Other |
| 349 | `o_futra` | `o_intdatd_if` | Income/Finance |
| 350 | `o_futrb` | `o_intdatm_if` | Income/Finance |
| 351 | `o_futrc` | `o_intdaty_if` | Income/Finance |
| 352 | `o_futrd` | `o_doby_if` | Income/Finance |
| 353 | `o_futre` | `o_age_if` | Income/Finance |
| 354 | `o_futrf` | `o_ppsex` | Other |
| 355 | `o_futrg` | `o_fnpid` | Other |
| 356 | `o_futrh` | `o_mnpid` | Other |
| 357 | `o_futri` | `o_pn1pid` | Other |
| 358 | `o_futrj` | `o_pn1pno` | Other |
| 359 | `o_futrk` | `o_pn1sex` | Other |
| 360 | `o_futrl` | `o_pn2pid` | Other |
| 361 | `o_paju` | `o_pn2pno` | Other |
| 362 | `o_pacob` | `o_pn2sex` | Other |
| 363 | `o_payruk` | `o_pns1pid` | Other |
| 364 | `o_pgprob` | `o_pns1pno` | Other |
| 365 | `o_pgmrob` | `o_pns1sex` | Other |
| 366 | `o_paedqf` | `o_pns2pid` | Other |
| 367 | `o_maju` | `o_pns2pno` | Other |
| 368 | `o_macob` | `o_pns2sex` | Other |
| 369 | `o_mayruk` | `o_grfpid` | Other |
| 370 | `o_mgprob` | `o_grmpid` | Other |
| 371 | `o_mgmrob` | `o_hhsize` | Other |
| 372 | `o_maedqf` | `o_jlsoc20_cc` | Classification |
| 373 | `o_lvag16` | `o_pasoc20_cc` | Classification |
| 374 | `o_agelh` | `o_masoc20_cc` | Classification |
| 375 | `o_lvag14` | `o_yasoc20_cc` | Classification |
| 376 | `o_ynlp14` | `o_j1soc20_cc` | Classification |
| 377 | `o_natid1` | `o_jbsoc20_cc` | Classification |
| 378 | `o_natid2` | `o_gigempjob2` | Other |
| 379 | `o_natid3` | `o_gigemptyp1` | Other |
| 380 | `o_natid4` | `o_gigemptyp2` | Other |
| 381 | `o_natid5` | `o_gigemptyp3` | Other |
| 382 | `o_natid6` | `o_gigemptyp4` | Other |
| 383 | `o_natid97` | `o_gigemptyp5` | Other |
| 384 | `o_racel` | `o_gigemptyp6` | Other |
| 385 | `o_racelo_code` | `o_gigemptyp7` | Other |
| 386 | `o_racelt` | `o_gigemptyp8` | Other |
| 387 | `o_racelwt` | `o_gigemptyp9` | Other |
| 388 | `o_racelmt` | `o_gigemptyp10` | Other |
| 389 | `o_racelat` | `o_gigemptyp96` | Other |
| 390 | `o_racelbt` | `o_gigemptyp97` | Other |
| 391 | `o_racelot_code` | `o_zerohour` | Other |
| 392 | `o_oprlg` | `o_jbsemp` | Other |
| 393 | `o_oprlg0ni` | `o_jbterm1` | Other |
| 394 | `o_nirel` | `o_jbterm2` | Other |
| 395 | `o_niact` | `o_jbbgy` | Other |
| 396 | `o_oprlg0` | `o_jbbgm` | Other |
| 397 | `o_oprlg1` | `o_jbbgd` | Other |
| 398 | `o_servuse1` | `o_owwahnew` | Other |
| 399 | `o_servuse2` | `o_owmaintrv` | Other |
| 400 | `o_servuse3` | `o_jbhrs` | Other |
| 401 | `o_servuse4` | `o_jbsize` | Other |
| 402 | `o_servuse5` | `o_jbmngr` | Other |
| 403 | `o_servuse6` | `o_jbmain` | Other |
| 404 | `o_servuse7` | `o_julksoc00_1_cc` | Classification |
| 405 | `o_servuse8` | `o_julksoc00_2_cc` | Classification |
| 406 | `o_servuse9` | `o_julksoc00_3_cc` | Classification |
| 407 | `o_servuse10` | `o_julksoc10_1_cc` | Classification |
| 408 | `o_servuse96` | `o_julksoc10_2_cc` | Classification |
| 409 | `o_health` | `o_julksoc10_3_cc` | Classification |
| 410 | `o_disdif1` | `o_julksoc20_1_cc` | Classification |
| 411 | `o_disdif2` | `o_julksoc20_2_cc` | Classification |
| 412 | `o_disdif3` | `o_julksoc20_3_cc` | Classification |
| 413 | `o_disdif4` | `o_j2pay_if` | Income/Finance |
| 414 | `o_disdif5` | `o_fimngrs_tc` | Other |
| 415 | `o_disdif6` | `o_fimngrs_dv` | Derived |
| 416 | `o_disdif7` | `o_fimnlabgrs_tc` | Other |
| 417 | `o_disdif8` | `o_fimnlabgrs_dv` | Derived |
| 418 | `o_disdif9` | `o_fimnlabnet_tc` | Other |
| 419 | `o_disdif10` | `o_fimnlabnet_dv` | Derived |
| 420 | `o_disdif11` | `o_fiyrinvinc_tc` | Other |
| 421 | `o_disdif12` | `o_fiyrinvinc_dv` | Derived |
| 422 | `o_disdif96` | `o_fibenothr_tc` | Other |
| 423 | `o_dissev1` | `o_fibenothr_dv` | Derived |
| 424 | `o_dissev2` | `o_paygl` | Other |
| 425 | `o_dissev3` | `o_paynl` | Other |
| 426 | `o_dissev4` | `o_jsprf` | Other |
| 427 | `o_dissev5` | `o_paygu_dv` | Derived |
| 428 | `o_dissev6` | `o_payg_dv` | Derived |
| 429 | `o_dissev7` | `o_paynu_dv` | Derived |
| 430 | `o_dissev8` | `o_payn_dv` | Derived |
| 431 | `o_dissev9` | `o_seearngrs_dv` | Derived |
| 432 | `o_dissev10` | `o_seearnnet_dv` | Derived |
| 433 | `o_dissev11` | `o_j2pay_dv` | Derived |
| 434 | `o_dissev12` | `o_j2paynet_dv` | Derived |
| 435 | `o_discrim` | `o_ff_ivlolw` | Other |
| 436 | `o_discrimgrd1` | `o_ff_jbsemp` | Other |
| 437 | `o_discrimgrd2` | `o_ff_jbmngr` | Other |
| 438 | `o_discrimgrd3` | `o_ff_jbsize` | Other |
| 439 | `o_discrimgrd4` | `o_ff_jbstat` | Other |
| 440 | `o_discrimgrd5` | `o_ff_emplw` | Other |
| 441 | `o_discrimgrd6` | `o_ff_bentype01` | Other |
| 442 | `o_discrimgrd7` | `o_ff_bentype02` | Other |
| 443 | `o_discrimgrd8` | `o_ff_bentype03` | Other |
| 444 | `o_discrimgrd9` | `o_ff_bentype04` | Other |
| 445 | `o_discrimgrd10` | `o_ff_bentype05` | Other |
| 446 | `o_mhcondn8` | `o_ff_bentype06` | Other |
| 447 | `o_mhcondn9` | `o_ff_bentype07` | Other |
| 448 | `o_mhcondn6` | `o_ff_bentype08` | Other |
| 449 | `o_mhcondn19` | `o_ff_bentype09` | Other |
| 450 | `o_mhcondn10` | `o_ff_bentype10` | Other |
| 451 | `o_mhcondn4` | `o_ff_bentype11` | Other |
| 452 | `o_mhcondn2` | `o_ff_bentype12` | Other |
| 453 | `o_mhcondn11` | `o_ff_bentype13` | Other |
| 454 | `o_mhcondn12` | `o_ff_bentype14` | Other |
| 455 | `o_mhcondn5` | `o_ff_bentype15` | Other |
| 456 | `o_mhcondn13` | `o_ff_bentype16` | Other |
| 457 | `o_mhcondn14` | `o_ff_bentype17` | Other |
| 458 | `o_mhcondn3` | `o_ff_bentype18` | Other |
| 459 | `o_mhcondn15` | `o_ff_bentype19` | Other |
| 460 | `o_mhcondn16` | `o_ff_bentype20` | Other |
| 461 | `o_mhcondn17` | `o_ff_bentype21` | Other |
| 462 | `o_mhcondn18` | `o_ff_bentype22` | Other |
| 463 | `o_mhcondn97` | `o_ff_bentype23` | Other |
| 464 | `o_mhcondn96` | `o_ff_bentype24` | Other |
| 465 | `o_hcondnew1` | `o_ff_bentype25` | Other |
| 466 | `o_hcondnew2` | `o_ff_bentype26` | Other |
| 467 | `o_hcondnew3` | `o_ff_bentype27` | Other |
| 468 | `o_hcondnew4` | `o_ff_bentype28` | Other |
| 469 | `o_hcondnew5` | `o_ff_bentype29` | Other |
| 470 | `o_hcondnew6` | `o_ff_bentype30` | Other |
| 471 | `o_hcondnew7` | `o_ff_bentype31` | Other |
| 472 | `o_hcondnew8` | `o_ff_bentype32` | Other |
| 473 | `o_hcondnew11` | `o_ff_bentype33` | Other |
| 474 | `o_hcondnew21` | `o_ff_bentype34` | Other |
| 475 | `o_hcondnew28` | `o_ff_bentype35` | Other |
| 476 | `o_hcondnew10` | `o_ff_bentype36` | Other |
| 477 | `o_hcondnew12` | `o_ff_bentype37` | Other |
| 478 | `o_hcondnew13` | `o_ff_bentype38` | Other |
| 479 | `o_hcondnew14` | `o_ff_bentype39` | Other |
| 480 | `o_hcondnew15` | `o_ff_bentype40` | Other |
| 481 | `o_hcondnew16` | `o_ff_bentype41` | Other |
| 482 | `o_hcondnew19` | `o_ff_ivintlang` | Other |
| 483 | `o_hcondnew23` | `o_ff_yr2uk4` | Other |
| 484 | `o_hcondnew24` | `o_ff_oprlg` | Other |
| 485 | `o_hcondnew29` | `o_ff_oprlg0` | Other |
| 486 | `o_hcondnew26` | `o_ff_oprlg1` | Other |
| 487 | `o_hcondnew27` | `o_ff_oprlg0ni` | Other |
| 488 | `o_hcondnew18` | `o_ff_ukborn` | Other |
| 489 | `o_hcondnew96` | `o_ff_bentype42` | Other |
| 490 | `o_arthtypn` | `o_ff_bentype43` | Other |
| 491 | `o_cancertypn1` | `o_ff_bentype44` | Other |
| 492 | `o_cancertypn2` | `o_ff_bentype45` | Other |
| 493 | `o_cancertypn3` | `o_ff_bentype46` | Other |
| 494 | `o_cancertypn4` | `o_sex_dv` | Derived |
| 495 | `o_cancertypn5` | `o_age_dv` | Derived |
| 496 | `o_cancertypn6` | `o_intdatd_dv` | Derived |
| 497 | `o_cancertypn8` | `o_intdatm_dv` | Derived |
| 498 | `o_cancertypn7` | `o_intdaty_dv` | Derived |
| 499 | `o_diabetestypn` | `o_doby_dv` | Derived |
| 500 | `o_brainnervtypn1` | `o_pensioner_dv` | Derived |
| 501 | `o_brainnervtypn2` | `o_marstat_dv` | Derived |
| 502 | `o_brainnervtypn4` | `o_npn_dv` | Derived |
| 503 | `o_brainnervtypn5` | `o_npns_dv` | Derived |
| 504 | `o_brainnervtypn6` | `o_ngrp_dv` | Derived |
| 505 | `o_spleenoutn` | `o_nnsib_dv` | Derived |
| 506 | `o_hcondncode1` | `o_nnssib_dv` | Derived |
| 507 | `o_hcondncode3` | `o_npensioner_dv` | Derived |
| 508 | `o_hcondncode4` | `o_j1nssec8_dv` | Derived |
| 509 | `o_hcondncode5` | `o_panssec8_dv` | Derived |
| 510 | `o_hcondncode6` | `o_manssec8_dv` | Derived |
| 511 | `o_hcondncode7` | `o_nisced11_dv` | Derived |
| 512 | `o_hcondncode8` | `o_yanssec8_dv` | Derived |
| 513 | `o_hcondncode10` | `o_scdassat_dv` | Derived |
| 514 | `o_hcondncode11` | `o_scdascoh_dv` | Derived |
| 515 | `o_hcondncode12` | `o_scdata_dv` | Derived |
| 516 | `o_hcondncode15` | `o_ethn_dv` | Derived |
| 517 | `o_hcondncode16` | `o_fimnmisc_dv` | Derived |
| 518 | `o_hcondncode19` | `o_fimnprben_dv` | Derived |
| 519 | `o_hcondncode21` | `o_fimninvnet_dv` | Derived |
| 520 | `o_hcondncode23` | `o_fimnpen_dv` | Derived |
| 521 | `o_hcondncode24` | `o_fimnsben_dv` | Derived |
| 522 | `o_hcondncode25` | `o_fimnnet_dv` | Derived |
| 523 | `o_hcondncode26` | `o_racel_dv` | Derived |
| 524 | `o_hcondncode27` | `o_addrmov_dv` | Derived |
| 525 | `o_hcondncode28` | `o_distmov_dv` | Derived |
| 526 | `o_hcondncode29` | `o_country` | Other |
| 527 | `o_hcondncode30` | `o_gor_dv` | Derived |
| 528 | `o_hcondncode31` | `o_urban_dv` | Derived |
| 529 | `o_hcondncode32` | `o_hhresp_dv` | Derived |
| 530 | `o_hcondncode33` | `o_xtra5min_dv` | Derived |
| 531 | `o_hcondncode34` | `o_xtra5minosm_dv` | Derived |
| 532 | `o_hcondncode35` | `o_agegr5_dv` | Derived |
| 533 | `o_hcondncode36` | `o_agegr10_dv` | Derived |
| 534 | `o_hcondncode38` | `o_agegr13_dv` | Derived |
| 535 | `o_hcondncode39` | `o_livesp_dv` | Derived |
| 536 | `o_hcondncode40` | `o_cohab_dv` | Derived |
| 537 | `o_hcondncode41` | `o_single_dv` | Derived |
| 538 | `o_hcondncode42` | `o_mastat_dv` | Derived |
| 539 | `o_hcondncode66` | `o_hhtype_dv` | Derived |
| 540 | `o_hcondncode67` | `o_buno_dv` | Derived |
| 541 | `o_hcondncode68` | `o_depchl_dv` | Derived |
| 542 | `o_hcondncode69` | `o_nchild_dv` | Derived |
| 543 | `o_hcondncode70` | `o_ndepchl_dv` | Derived |
| 544 | `o_hcondncode71` | `o_adresp15_dv` | Derived |
| 545 | `o_hcondncode72` | `o_respm16_dv` | Derived |
| 546 | `o_hcondncode73` | `o_respf16_dv` | Derived |
| 547 | `o_hcondncode74` | `o_rach16_dv` | Derived |
| 548 | `o_hcondncode75` | `o_hrpid` | Other |
| 549 | `o_hcondncode76` | `o_hrpno` | Other |
| 550 | `o_hcondncode77` | `o_ppid` | Other |
| 551 | `o_hcondncode78` | `o_ppno` | Other |
| 552 | `o_hcondncode79` | `o_sppid` | Other |
| 553 | `o_hcondncode80` | `o_sppno` | Other |
| 554 | `o_hcondncode81` | `o_fnpno` | Other |
| 555 | `o_hcondncode82` | `o_fnspid` | Other |
| 556 | `o_hcondncode83` | `o_fnspno` | Other |
| 557 | `o_hcondncode84` | `o_mnpno` | Other |
| 558 | `o_hcondncode85` | `o_mnspid` | Other |
| 559 | `o_hcondncode86` | `o_mnspno` | Other |
| 560 | `o_hcondncode87` | `o_grfpno` | Other |
| 561 | `o_hcondncode88` | `o_grmpno` | Other |
| 562 | `o_hcondncode89` | `o_qfhigh_dv` | Derived |
| 563 | `o_hcondncode97` | `o_nqfhigh_dv` | Derived |
| 564 | `o_hcondncode96` | `o_qfhighfl_dv` | Derived |
| 565 | `o_mhcond8` | `o_hiqual_dv` | Derived |
| 566 | `o_mhcond9` | `o_nhiqual_dv` | Derived |
| 567 | `o_mhcond6` | `o_isced11_dv` | Derived |
| 568 | `o_mhcond19` | `o_nnmpsp_dv` | Derived |
| 569 | `o_mhcond10` | `o_nmpsp_dv` | Derived |
| 570 | `o_mhcond4` | `o_nunmpsp_dv` | Derived |
| 571 | `o_mhcond2` | `o_jbft_dv` | Derived |
| 572 | `o_mhcond11` | `o_jbsoc00_cc` | Classification |
| 573 | `o_mhcond12` | `o_jbsoc10_cc` | Classification |
| 574 | `o_mhcond5` | `o_jbsic07_cc` | Classification |
| 575 | `o_mhcond13` | `o_jbiindb_dv` | Derived |
| 576 | `o_mhcond14` | `o_jbes2000` | Other |
| 577 | `o_mhcond3` | `o_jbseg_dv` | Derived |
| 578 | `o_mhcond15` | `o_jbrgsc_dv` | Derived |
| 579 | `o_mhcond16` | `o_jbnssec_dv` | Derived |
| 580 | `o_mhcond17` | `o_jbnssec8_dv` | Derived |
| 581 | `o_mhcond18` | `o_jbnssec5_dv` | Derived |
| 582 | `o_mhcond97` | `o_jbnssec3_dv` | Derived |
| 583 | `o_mhcond96` | `o_jbisco88_cc` | Classification |
| 584 | `o_hcond1` | `o_jlsoc00_cc` | Classification |
| 585 | `o_hcond2` | `o_jlsoc10_cc` | Classification |
| 586 | `o_hcond3` | `o_jlsic07_cc` | Classification |
| 587 | `o_hcond4` | `o_jliindb_dv` | Derived |
| 588 | `o_hcond5` | `o_jles2000` | Other |
| 589 | `o_hcond6` | `o_jlseg_dv` | Derived |
| 590 | `o_hcond7` | `o_jlrgsc_dv` | Derived |
| 591 | `o_hcond8` | `o_jlnssec_dv` | Derived |
| 592 | `o_hcond11` | `o_jlnssec8_dv` | Derived |
| 593 | `o_hcond21` | `o_jlnssec5_dv` | Derived |
| 594 | `o_hcond28` | `o_jlnssec3_dv` | Derived |
| 595 | `o_hcond10` | `o_jlisco88_cc` | Classification |
| 596 | `o_hcond12` | `o_pasoc90_cc` | Classification |
| 597 | `o_hcond13` | `o_pasoc00_cc` | Classification |
| 598 | `o_hcond14` | `o_pasoc10_cc` | Classification |
| 599 | `o_hcond15` | `o_masoc90_cc` | Classification |
| 600 | `o_hcond16` | `o_masoc00_cc` | Classification |
| 601 | `o_hcond19` | `o_masoc10_cc` | Classification |
| 602 | `o_hcond23` | `o_j1soc90_cc` | Classification |
| 603 | `o_hcond24` | `o_j1soc00_cc` | Classification |
| 604 | `o_hcond29` | `o_j1soc10_cc` | Classification |
| 605 | `o_hcond26` | `o_yasoc90_cc` | Classification |
| 606 | `o_hcond27` | `o_yasoc00_cc` | Classification |
| 607 | `o_hcond18` | `o_yasoc10_cc` | Classification |
| 608 | `o_hcond96` | `o_scghq1_dv` | Derived |
| 609 | `o_arthtyp` | `o_scghq2_dv` | Derived |
| 610 | `o_cancertyp1` | `o_sf12pcs_dv` | Derived |
| 611 | `o_cancertyp2` | `o_sf12mcs_dv` | Derived |
| 612 | `o_cancertyp3` | `o_scflag_dv` | Derived |
| 613 | `o_cancertyp4` | `o_payu_dv` | Derived |
| 614 | `o_cancertyp5` | `o_paygu_if` | Income/Finance |
| 615 | `o_cancertyp6` | `o_paynu_if` | Income/Finance |
| 616 | `o_cancertyp8` | `o_seearngrs_if` | Income/Finance |
| 617 | `o_cancertyp7` | `o_fiyrinvinc_if` | Income/Finance |
| 618 | `o_diabetestyp` | `o_fibenothr_if` | Income/Finance |
| 619 | `o_brainnervtyp1` | `o_fimnlabgrs_if` | Income/Finance |
| 620 | `o_brainnervtyp2` | `o_fimngrs_if` | Income/Finance |
| 621 | `o_brainnervtyp4` | `o_inding2_lw` | Weight |
| 622 | `o_brainnervtyp5` | `o_inding2_xw` | Weight |
| 623 | `o_brainnervtyp6` | `o_indpxus_lw` | Weight |
| 624 | `o_spleenout` | `o_indpxub_lw` | Weight |
| 625 | `o_hcondcode1` | `o_indpxui_lw` | Weight |
| 626 | `o_hcondcode3` | `o_indin91_lw` | Weight |
| 627 | `o_hcondcode4` | `o_indin01_lw` | Weight |
| 628 | `o_hcondcode5` | `o_indinus_lw` | Weight |
| 629 | `o_hcondcode6` | `o_indinub_lw` | Weight |
| 630 | `o_hcondcode7` | `o_indinui_lw` | Other |
| 631 | `o_hcondcode8` | `o_indscus_lw` | Weight |
| 632 | `o_hcondcode10` | `o_indscub_lw` | Weight |
| 633 | `o_hcondcode11` | `o_indscui_lw` | Other |
| 634 | `o_hcondcode12` | `o_ind5mus_lw` | Weight |
| 635 | `o_hcondcode15` | `o_ind5mus_xw` | Weight |

## 5. Identifiers That Permit Joins

| Identifier | Column | Description | Join Target |
|-----------|--------|-------------|-------------|
| **pidp** | `pidp` | Cross-wave person ID | All UKHLS waves (`a_indresp` … `o_indresp`), `xwavedat` |
| **pid** | `pid` | Original BHPS person ID | BHPS data (for BHPS sample members; -8 for others) |
| **o_hidp** | `o_hidp` | Wave 15 household ID | `o_hhresp`, `o_egoalt`, `o_income` |
| **o_pno** | `o_pno` | Person number in household | Household-level files within Wave 15 |

## 6. Missing-Value Codes

UKHLS uses negative integer codes for missing data:

| Code | Meaning |
|------|--------|
| `-1` | Don't know |
| `-2` | Refused |
| `-7` | Proxy respondent |
| `-8` | Inapplicable (routed out / not asked) |
| `-9` | Missing |

Float equivalents (`-1.0`, `-2.0`, `-8.0`, `-9.0`) appear in numeric columns.
No blanks were observed in the data rows; every cell has a value or a missing code.

## 7. Survey Weights

Weight variables are located in **row 2** of the CSV (positions 621–635):

| Weight Variable | Description |
|----------------|-------------|
| `o_ind5mus_lw` | Individual 5-minute module, UK, longitudinal |
| `o_ind5mus_xw` | Individual 5-minute module, UK, cross-sectional |
| `o_indin01_lw` | Individual Innovation Panel 01, longitudinal |
| `o_indin91_lw` | Individual Innovation Panel 91, longitudinal |
| `o_inding2_lw` | Individual design weight 2, longitudinal |
| `o_inding2_xw` | Individual design weight 2, cross-sectional |
| `o_indinub_lw` | Individual main interview, GB, longitudinal |
| `o_indinui_lw` | Individual main interview, NI, longitudinal |
| `o_indinus_lw` | Individual main interview, UK, longitudinal |
| `o_indpxub_lw` | Individual proxy, GB, longitudinal |
| `o_indpxui_lw` | Individual proxy, NI, longitudinal |
| `o_indpxus_lw` | Individual proxy, UK, longitudinal |
| `o_indscub_lw` | Individual self-completion, GB, longitudinal |
| `o_indscui_lw` | Individual self-completion, NI, longitudinal |
| `o_indscus_lw` | Individual self-completion, UK, longitudinal |

## 8. Row Count Verification

| Metric | Value |
|--------|-------|
| Lines in file | 14,870 |
| Header rows | 2 |
| Data rows | 14,868 |
| Unique `pidp` values | To be verified at Bronze load |
| Expected: 1 row per respondent per wave | Yes |
