# P3 rescue — all 5 paths (scratch, repo untouched)

Criterion: |V_id(OPA843)| must stay < 1.2V abs-max at ALL temps,
target cold margin >= 100mV. Also track f_lo (spec cost) and U_B3 PM.
BAT54 model is APPROXIMATE (Is=2.2e-7 N=1.05 Rs=0.6 Cjo=10p Bv=30) -- leakage/noise NOT verified.

| variant | Vid@27C | Vid@0C | Vid@-20C | margin@-20C mV | I_b3 mA | f_lo Hz | pkMid dB | U_B3 PM | verdict |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| BASE_470u | 0.8633 | 0.9053 | 0.9359 | +264.1 | 10.41 | 3.37 | +0.0291 | 83.73 | PASS |
| P3_100n | 1.1494 | 1.2331 | 1.2943 | -94.3 | 10.42 | 15814.5 | +0.0176 | 83.82 | abs-max FAIL |
| R1_470R | 1.0779 | 1.1675 | 1.2331 | -33.1 | 4.96 | 15811.28 | +0.0183 | 84.11 | abs-max FAIL |
| R2_1k | 1.0097 | 1.1051 | 1.175 | +25.0 | 2.37 | 15798.4 | +0.0211 | 85.89 | margin<100mV |
| R3_2k2 | 0.9396 | 1.041 | 1.1154 | +84.6 | 1.09 | 15739.08 | +0.0347 | 89.9 | margin<100mV |
| S1_BAT54 | 0.3883 | 0.5407 | 0.6527 | +547.3 | 12.2 | 15800.86 | +0.0206 | 84.95 | PASS |
| C1_1u | 1.1718 | 1.2558 | 1.3172 | -117.2 | 10.41 | 1437.47 | +0.0270 | 83.71 | abs-max FAIL |
| C2_2u2 | 1.1723 | 1.256 | 1.3171 | -117.1 | 10.41 | 687.44 | +0.0275 | 83.71 | abs-max FAIL |
| C3_4u7 | 1.101 | 1.1588 | 1.545 | -345.0 | 10.4 | 329.39 | +0.0276 | 83.71 | abs-max FAIL |
| C4_10u | 1.1699 | 1.2124 | 1.2432 | -43.2 | 10.41 | 156.54 | +0.0277 | 83.71 | abs-max FAIL |
| C5_22u | 1.0026 | 1.0449 | 1.0756 | +124.4 | 10.41 | 71.54 | +0.0277 | 83.71 | PASS |
| C6_47u | 0.9254 | 0.9675 | 0.9981 | +201.9 | 10.41 | 33.57 | +0.0277 | 83.71 | PASS |
| D1_FBgnd | 1.2979 | 1.3929 | 1.4626 | -262.6 | 10.41 | 15816.61 | +0.0171 | 81.08 | abs-max FAIL |
| D2_diffBAV | 0.656 | 0.7067 | 0.7434 | +456.6 | 10.45 | 15821.09 | +0.0162 | 74.74 | PASS |
| D3_diffBAT | 0.2896 | 0.3707 | 0.4303 | +769.7 | 10.61 | 15858.71 | +0.1523 | 46.66 | PASS |

## 3C polarity-flip check for PASS candidates (0C, worst case)

| variant | Vid_flip@0C | margin mV | verdict |
| :--- | ---: | ---: | :--- |
| BASE_470u | 1.2702 | -70.2 | abs-max FAIL |
| S1_BAT54 | 0.5751 | +624.9 | PASS |
| C5_22u | 1.2754 | -75.4 | abs-max FAIL |
| C6_47u | 1.2755 | -75.5 | abs-max FAIL |
| D2_diffBAV | 0.7109 | +489.1 | PASS |
| D3_diffBAT | 0.3726 | +827.4 | PASS |
