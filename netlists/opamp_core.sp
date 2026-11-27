* ------------------------------------------------------------------
* Two-stage Miller-compensated CMOS OTA
* ports: inp inn out vdd vss nb pb
* M1,M2  NMOS differential pair        M3,M4  PMOS mirror load (M3 diode)
* M5     NMOS tail source (k5 * Iref)  M7     NMOS second stage
* M6     PMOS stage-2 load (1:1 mirror of MP0)
* M8     NMOS reference diode          M9 / MP0 stage-2 bias branch (k9 * Iref)
* Cc,Rz  Miller compensation with nulling resistor
* ------------------------------------------------------------------
.subckt amp_core inp inn out vdd vss nb pb vbn
M1 n1 inp ns  vss nmos180 W=130.000u L=3.000u
M2 n2 inn ns  vss nmos180 W=130.000u L=3.000u
M3 n1 n1  vdd vdd pmos180 W=40.000u L=3.500u
M4 n2 n1  vdd vdd pmos180 W=40.000u L=3.500u
M5 nx nb  vss vss nmos180 W=4.800u L=0.500u
M5C ns vbn nx vss nmos180 W=60.000u L=1.000u
M7 out n2 vss vss nmos180 W=9.830u L=4.000u
M6 out pb vdd vdd pmos180 W=53.000u L=4.000u
CC n2 ncz 12.000p
RZ ncz out 3000.0
.ends amp_core
