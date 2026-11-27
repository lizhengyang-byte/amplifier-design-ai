"""Netlist builders for a two-stage Miller-compensated CMOS operational amplifier.

Everything is generated from one sizing dictionary, so the design flow is
reproducible:  sizing dict -> netlists -> ngspice -> metrics -> report.

Topology (0.18 um bulk CMOS, 1.8 V):

        VDD                VDD                  VDD
         |                  |                    |
        M3(diode)--M4       M6 (1:1 mirror MP0)  MP0(diode) <- M9 (k9*Iref)
         |          |       |                    |
   inp--M1          M2--n2--M7(out)              pb
         |          |       |
        ns(M5 tail)    vss   vss
"""

SPEC = {
    "vdd": 1.8,
    "cl": 2.0e-12,
    "a0_db_min": 60.0,
    "gbw_hz_min": 10.0e6,
    "pm_deg_min": 60.0,
    "sr_vus_min": 5.0,
    "power_w_max": 1.0e-3,
    "cmrr_db_min": 70.0,
    "psrr_db_min": 45.0,
    "swing_vpp_min": 1.0,
    "icmr_min": 0.70,
    "icmr_max": 1.40,
}

# Initial sizing produced by the analytic stage (scripts/design_sizing.py).
INIT_SIZING = {
    "l1": 3.0e-6,  "w1": 130.0e-6,
    "l3": 3.5e-6,  "w3": 40.0e-6,
    "l5": 0.5e-6,  "w5": 4.8e-6,
    "l5c": 1.0e-6, "w5c": 60.0e-6,
    "l6": 4.0e-6,  "w6": 53.0e-6,
    "l7": 4.0e-6,  "w7": 9.83e-6,
    "l8": 0.5e-6,  "w8": 1.07e-6,
    "l9": 1.0e-6,  "w9": 12.8e-6,
    "l10": 0.5e-6, "w10": 0.9e-6,
    "lmp1": 2.0e-6, "wmp1": 4.4e-6,
    "cc": 12.0e-12,
    "rz": 3.0e3,
    "rb": 57.5e3,
    "cl": 2.0e-12,
    "vcm": 0.9,
}

NETLIST_HEADER = """* {title}
.include models/cmos180.mod
.include netlists/opamp_core.sp
.option gmin=1e-13 abstol=1e-13 reltol=1e-4 itl1=300
"""


def um(x):
    return f"{x*1e6:.3f}u"


def core_subckt(px):
    return f"""* ------------------------------------------------------------------
* Two-stage Miller-compensated CMOS OTA
* ports: inp inn out vdd vss nb pb
* M1,M2  NMOS differential pair        M3,M4  PMOS mirror load (M3 diode)
* M5     NMOS tail source (k5 * Iref)  M7     NMOS second stage
* M6     PMOS stage-2 load (1:1 mirror of MP0)
* M8     NMOS reference diode          M9 / MP0 stage-2 bias branch (k9 * Iref)
* Cc,Rz  Miller compensation with nulling resistor
* ------------------------------------------------------------------
.subckt amp_core inp inn out vdd vss nb pb vbn
M1 n1 inp ns  vss nmos180 W={um(px['w1'])} L={um(px['l1'])}
M2 n2 inn ns  vss nmos180 W={um(px['w1'])} L={um(px['l1'])}
M3 n1 n1  vdd vdd pmos180 W={um(px['w3'])} L={um(px['l3'])}
M4 n2 n1  vdd vdd pmos180 W={um(px['w3'])} L={um(px['l3'])}
M5 nx nb  vss vss nmos180 W={um(px['w5'])} L={um(px['l5'])}
M5C ns vbn nx vss nmos180 W={um(px['w5c'])} L={um(px['l5c'])}
M7 out n2 vss vss nmos180 W={um(px['w7'])} L={um(px['l7'])}
M6 out pb vdd vdd pmos180 W={um(px['w6'])} L={um(px['l6'])}
CC n2 ncz {px['cc']*1e12:.3f}p
RZ ncz out {px['rz']:.1f}
.ends amp_core
"""


def bias_net(px):
    """Reference branch + PMOS bias branch; all mirror ratios come from W/L."""
    return f"""* bias: Iref = (VDD - Vgs8)/RB ; M5 = k5*Iref ; M9 = k9*Iref
RB vdd nb {px['rb']:.1f}
MB nb nb vss vss nmos180 W={um(px['w8'])} L={um(px['l8'])}
M9 pb nb vss vss nmos180 W={um(px['w9'])} L={um(px['l9'])}
MP0 pb pb vdd vdd pmos180 W={um(px['w6'])} L={um(px['l6'])}
* cascode gate bias: MP1 (k/16 of the stage-2 current) into the M10 diode
MP1 vbn pb vdd vdd pmos180 W={um(px['wmp1'])} L={um(px['lmp1'])}
M10 vbn vbn vss vss nmos180 W={um(px['w10'])} L={um(px['l10'])}
"""


def nodeset(px):
    return f""".nodeset v(nb)=0.690 v(pb)=0.900 v(xamp.ns)={px['vcm'] - 0.65:.3f}
+ v(xamp.n1)=0.900 v(xamp.n2)=0.900 v(out)={px['vcm']:.3f}
"""


def _base(px, title):
    return (NETLIST_HEADER.format(title=title) + bias_net(px) +
            "VDD vdd 0 1.8\nVSS vss 0 0\n")


def tb_op(px):
    return _base(px, "DC operating point") + f"""XAMP inp inn out vdd vss nb pb vbn amp_core
VINP inp 0 {px['vcm']}
VINN inn 0 {px['vcm']}
LFB out inn 1e6
{nodeset(px)}
.op
.control
run
wrdata results/raw/op_point.txt v(out) i(VDD) @m.xamp.m5[id] @m.xamp.m7[id] @m.xamp.m6[id] @m.xamp.m1[id] @m.xamp.m3[id] v(xamp.ns) v(xamp.n1) v(xamp.n2) v(nb) v(pb)
.endc
.end
"""


def tb_ac(px, tag="ac"):
    return _base(px, "Open-loop AC") + f"""XAMP inp inn out vdd vss nb pb vbn amp_core
VINP inp 0 {px['vcm']} AC 0.5
VINN inn 0 {px['vcm']} AC -0.5
LFB out inn 1e6
CL out 0 {px['cl']*1e12:.3f}p
{nodeset(px)}
.ac dec 20 1 1g
.control
run
wrdata results/raw/{tag}_gain.txt vdb(out) vp(out)
.endc
.end
"""


def tb_ac_cm(px, tag="cmrr"):
    return _base(px, "CMRR testbench") + f"""XAMP inp inn out vdd vss nb pb vbn amp_core
VINP inp 0 {px['vcm']} AC 1
VINN inn 0 {px['vcm']} AC 1
LFB out inn 1e6
CL out 0 {px['cl']*1e12:.3f}p
{nodeset(px)}
.ac dec 20 1 1meg
.control
run
wrdata results/raw/{tag}_gain.txt vdb(out) vp(out)
.endc
.end
"""


def tb_ac_psrr(px, tag="psrr"):
    return NETLIST_HEADER.format(title="PSRR+ testbench") + bias_net(px) + f"""VDD vdd 0 1.8 AC 1
VSS vss 0 0
XAMP inp inn out vdd vss nb pb vbn amp_core
VINP inp 0 {px['vcm']}
VINN inn 0 {px['vcm']}
LFB out inn 1e6
CL out 0 {px['cl']*1e12:.3f}p
{nodeset(px)}
.ac dec 20 1 1meg
.control
run
wrdata results/raw/{tag}_gain.txt vdb(out) vp(out)
.endc
.end
"""


def tb_buffer(px, tag="buffer", dc_sweep=False, tran=False):
    common = _base(px, "Unity-gain buffer") + f"""XAMP inp inn out vdd vss nb pb vbn amp_core
EBUF inp 0 out 0 1
CL out 0 {px['cl']*1e12:.3f}p
"""
    if dc_sweep:
        return common + """VINP inn 0 0
.dc VINP 0 1.8 0.01
.control
run
wrdata results/raw/%s_dc.txt v(out) i(VDD)
.endc
.end
""" % tag
    if tran:
        return common + """VINP inn 0 PULSE(0.4 1.4 20n 5n 5n 400n 1200n)
.tran 0.4n 700n
.control
run
wrdata results/raw/%s_tran.txt v(out) v(inn) i(VDD)
.endc
.end
""" % tag
    raise ValueError("analysis not selected")


def tb_icmr(px, tag="icmr"):
    return _base(px, "Input common-mode range") + f"""XAMP inp inn out vdd vss nb pb vbn amp_core
VINP inp 0 0.9
VINN inn 0 0.9
LFB out inn 1e6
{nodeset(px)}
.dc VINP 0 1.8 0.01
.control
run
wrdata results/raw/{tag}_dc.txt v(xamp.ns) v(xamp.n1) @m.xamp.m1[vdsat] @m.xamp.m5[vdsat] @m.xamp.m1[id]
.endc
.end
"""
