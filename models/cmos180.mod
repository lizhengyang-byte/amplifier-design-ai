* =====================================================================
* cmos180.mod -- Generic 0.18 um CMOS BSIM3v3 model card (educational)
* ---------------------------------------------------------------------
* 用途：开源可复现的模拟电路设计验证。参数取自公开的 0.18 um 体硅
* 工艺典型值（tox = 4.0 nm, |Vth| = 0.40 V, 峰值迁移率 600/150 cm2/Vs），
* 并保留短沟道效应（DIBL、CLM、迁移率退化、速度饱和）项。
*
* 本模型卡不是任何代工厂 PDK 的替代品：交付流片项目时，只需把本文件
* 替换为代工厂提供的模型文件（接口约定见 README "PDK 替换接口"），
* 网表、脚本与指标提取流程完全复用。
* =====================================================================

* ---- NMOS (BSIM3v3.3, LEVEL=49) -----------------------------------
.model nmos180 nmos (
+ level   = 49      version = 3.3    tnom    = 27
+ tox     = 4.0e-9  xj      = 1.0e-7  nch     = 2.0e17
+ vth0    = 0.40    k1      = 0.55    k2      = 0.10
+ k3      = 0.030   dvt0    = 2.2     dvt1    = 0.53
+ dvt2    = -0.50   dvt0w   = 0       dvt1w   = 0
+ dvt2w   = 0       keta    = -0.030  a1      = 0.30
+ a2      = 0.20    ags     = 0.20    a0      = 1.0
+ u0      = 600     ua      = 1.2e-9  ub      = 1.0e-19
+ uc      = -4.0e-11 rdsw    = 200     prwb    = 0
+ prwg    = 0       wr      = 1.0     wint    = 1.0e-8
+ lint    = 1.0e-8  wl      = 0       ww      = 0
+ wwl     = 0       w0      = 1.0e-6
+ pclm    = 0.01     pdiblc1 = 0.00    pdiblc2 = 0.00
+ drout   = 0.50    pscbe1  = 1.0e8   pscbe2  = 1.0e-5
+ pvag    = 0       vbm     = -3.0
+ cgso    = 1.0e-10 cgdo    = 1.0e-10 cgbo    = 0
+ cj      = 1.0e-5  cjsw    = 1.0e-10 pb      = 0.9
+ mj      = 0.5     mjsw    = 0.33    pbsw    = 0.9
+ capmod  = 2       xpart   = 0.5     binunit = 2
+ dwc     = 0       dlc     = 0       acm     = 0
+ mobmod  = 1
+ )

* ---- PMOS (BSIM3v3.3, LEVEL=49) -----------------------------------
.model pmos180 pmos (
+ level   = 49      version = 3.3    tnom    = 27
+ tox     = 4.0e-9  xj      = 1.0e-7  nch     = 1.0e17
+ vth0    = -0.40   k1      = 0.58    k2      = -0.10
+ k3      = -0.030  dvt0    = 2.2     dvt1    = 0.53
+ dvt2    = -0.50   dvt0w   = 0       dvt1w   = 0
+ dvt2w   = 0       keta    = -0.030  a1      = 0.30
+ a2      = 0.20    ags     = 0.20    a0      = 1.0
+ u0      = 150     ua      = 2.0e-9  ub      = 1.0e-19
+ uc      = -4.0e-11 rdsw    = 400     prwb    = 0
+ prwg    = 0       wr      = 1.0     wint    = 1.0e-8
+ lint    = 1.0e-8  wl      = 0       ww      = 0
+ wwl     = 0       w0      = 1.0e-6
+ pclm    = 0.01     pdiblc1 = 0.00    pdiblc2 = 0.00
+ drout   = 0.50    pscbe1  = 1.0e8   pscbe2  = 1.0e-5
+ pvag    = 0       vbm     = 3.0
+ cgso    = 1.0e-10 cgdo    = 1.0e-10 cgbo    = 0
+ cj      = 1.0e-5  cjsw    = 1.0e-10 pb      = 0.9
+ mj      = 0.5     mjsw    = 0.33    pbsw    = 0.9
+ capmod  = 2       xpart   = 0.5     binunit = 2
+ dwc     = 0       dlc     = 0       acm     = 0
+ mobmod  = 1
+ )
