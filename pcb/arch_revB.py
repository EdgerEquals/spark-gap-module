"""Trigger board RevB: architecture numbers (Derived, Claude 2026-11-09). Run: python3 arch_revB.py

Every input is a datasheet value (source in parts_revB.json / datasheets.json) or a design choice; nothing measured.
Where a datasheet gives no number, the input is marked OPEN and the result depends on a bench check.
"""
import json, math

P = json.load(open("parts_revB.json"))
A = P["arch"]

# ---------------- shot energy and coil power ----------------
C_ST, C_TOL = 47e-9, 0.05            # TDK C4532C0G2J473J: 47 nF, J = +-5 %
N_CH, F_TRIG = 5, 1000.0             # five coils taking turns; requirement: up to 1 kHz continuous
V_SET = 300.0                        # requirement: 300 V on the coil
COIL_P_MAX, COIL_E_MAX = 0.5, 10e-3  # ZS1052: 0.5 W, 10 mWs (Excelitas trigger-transformer table)
DIV_R = 2 * 10e6 + 121e3             # each divider, also that capacitor's bleed
RATIO = 121e3 / DIV_R

def e_shot(v, c=C_ST):
    return 0.5 * c * v * v

out = {}
out["E_shot_300V_nom_mJ"] = e_shot(V_SET) * 1e3
out["E_shot_300V_Cmax_mJ"] = e_shot(V_SET, C_ST * (1 + C_TOL)) * 1e3
out["rate_per_coil_Hz"] = F_TRIG / N_CH
out["coil_W_300V_nom"] = e_shot(V_SET) * F_TRIG / N_CH
out["coil_W_300V_Cmax"] = e_shot(V_SET, C_ST * (1 + C_TOL)) * F_TRIG / N_CH

# set point and over-voltage stop (resistor ratios; 1 % parts)
V3 = 3.3
G_SET = 39.2e3 / (30e3 + 39.2e3)
VSET_FS = V3 * G_SET
out["Vset_full_scale_V"] = VSET_FS / RATIO
out["duty_for_300V_pct"] = 100 * (V_SET * RATIO) / VSET_FS
VREF = V3 * 14e3 / 24e3
out["V_ovp_V"] = VREF / RATIO
out["coil_W_at_OVP_Cnom"] = e_shot(out["V_ovp_V"]) * F_TRIG / N_CH
out["coil_W_at_OVP_Cmax"] = e_shot(out["V_ovp_V"], C_ST * (1 + C_TOL)) * F_TRIG / N_CH
out["coil_E_at_OVP_mJ"] = e_shot(out["V_ovp_V"], C_ST * (1 + C_TOL)) * 1e3

# loads on the HV side at the set point
P_div = (N_CH + 1) * V_SET**2 / DIV_R          # five channel dividers + the OVP divider
out["P_dividers_W"] = P_div
out["bleed_tau_s"] = C_ST * DIV_R
P_need = e_shot(V_SET, C_ST * (1 + C_TOL)) * F_TRIG + P_div
out["P_needed_at_1kHz_W"] = P_need

# ---------------- charger: boundary-mode boost, peak current control ----------------
# Input current is a continuous triangle 0..IPK, so P_in = VIN * IPK / 2 * (V - VIN) / V * T / (T + t_dead),
# where V is the capacitor being charged and t_dead the ring-to-turn-on delay. No inductor or timing tolerance enters.
L, L_TOL = A["L"], A["L_tol"]
VIN = A["Vin"]
V3_TOL = A["v3_tol"]                         # MCP1792 output tolerance
RS, RS_TOL = 1.0, 0.01
RT, RM, RB_ = 28.4e3, 3.74e3, 806.0          # 3.3 V -> RT -> VTH_CS -> RM -> ZCD_REF -> RB_ -> 0 V
VOS = A["comp_vos_max"]                      # fast comparator offset, max
T_FILT = 1e3 * 220e-12                       # CS filter
T_LOOP = A["t_loop_max"]                     # comparator + flip-flop + driver + MOSFET turn-off, max
T_DEAD = A["t_dead"]                         # switch-node ring to turn-on (design value, bench check)
def vth(s):
    v3 = V3 * (1 + s * V3_TOL)
    k = (RM + RB_) * (1 + s * 0.01) / ((RM + RB_) * (1 + s * 0.01) + RT * (1 - s * 0.01))
    return v3 * k + s * VOS
def bcm(s, vout):
    v = {-1: A["Vin_lo"], 0: VIN, 1: A["Vin_hi"]}[s]
    l = L * (1 + s * L_TOL)
    ipk = vth(s) / (RS * (1 - s * RS_TOL)) + v / l * (T_FILT + T_LOOP if s >= 0 else 0.0)
    ton = l * ipk / v
    toff = l * ipk / (vout - v)
    per = ton + toff
    p_in = v * ipk / 2 * per / (per + T_DEAD)          # input current averages IPK/2 over ton + toff
    return dict(Vin=v, Ipk=ipk, ton_us=ton * 1e6, toff_us=toff * 1e6, f_kHz=1e-3 / (per + T_DEAD), P_in=p_in,
                P_out=p_in * (vout - 0) / vout if vout > v else p_in)
out["VTH_CS_nom_V"] = vth(0)
out["ZCD_switch_level_V"] = V3 * RB_ / (RT + RM + RB_) * (1e6 + 10e3) / 10e3
for tag, s_ in (("lo", -1), ("nom", 0), ("hi", +1)):
    out["bcm_" + tag + "_300V"] = bcm(s_, V_SET)
# recharge one capacitor from 0 V (first ~VIN + 10 V take restart cycles; counted at the 30 V rate) at the low corner
def recharge_ms(s, c=C_ST * (1 + C_TOL), v_end=V_SET, eff=1 - A["loss_allowance"]):
    t, v, dv = 0.0, 0.0, 0.5
    while v < v_end:
        vv = max(v, {-1: A['Vin_lo'], 0: VIN, 1: A['Vin_hi']}[s] + 15.0)
        p = bcm(s, vv)["P_in"] * eff
        t += c * (v + dv / 2) * dv / p; v += dv
    return t * 1e3
out["recharge_one_cap_ms_lo"] = recharge_ms(-1)
out["recharge_one_cap_ms_nom"] = recharge_ms(0)
lo = bcm(-1, V_SET); hi = bcm(+1, V_SET)
ALLOW = A["loss_allowance"]
out["delivered_lo_W_at_300V"] = lo["P_in"] * (1 - ALLOW)
# capability at 1 kHz: recharge must fit inside one trigger period (the next shot uses another, full channel; but the
# charger must keep up on average: one recharge per 1 ms)
out["meets_1kHz_at_lo"] = out["recharge_one_cap_ms_lo"] < 1.0
out["Ipk_hi_A"] = hi["Ipk"]
out["L_needs_Isat_above_A"] = hi["Ipk"] * 1.0
# conduction at the high corner, charger running continuously at 300 V
D = hi["ton_us"] / (hi["ton_us"] + hi["toff_us"])
irms_q = hi["Ipk"] * math.sqrt(D / 3)
RDS = A["Rds_on_max"] * A["Rds_hot_factor"]
out["Q6_conduction_W_hi"] = irms_q**2 * RDS
out["RS_W_hi"] = irms_q**2 * RS
irms_l = hi["Ipk"] / math.sqrt(3)
out["L1_Irms_hi_A"] = irms_l
out["L1_copper_W_hi"] = irms_l**2 * A["L_dcr_max"]
out["D6_avg_mA_hi"] = 1e3 * hi["P_in"] / V_SET
# ---------------- +15 V budget (isolated module output) ----------------
P_logic = A["P_logic_15V"]
P_pre = A["Vin_hi"]**2 / A["preload_R"] if A.get("preload_R") else 0.0
out["P15_avg_1kHz_W"] = P_need / (1 - ALLOW) + P_logic + P_pre     # hysteretic: the charger runs only as needed
out["P15_charger_running_hi_W"] = hi["P_in"] + P_logic + P_pre
out["module_rating_W"] = A["module_P_15V"]
out["module_margin_hi_pct"] = 100 * (1 - out["P15_charger_running_hi_W"] / A["module_P_15V"])

def show(d, ind=""):
    for k, v in d.items():
        if isinstance(v, dict):
            print(ind + k + ":"); show(v, ind + "  ")
        elif isinstance(v, float):
            print(f"{ind}{k}: {v:.4g}")
        else:
            print(f"{ind}{k}: {v}")
if __name__ == "__main__":
    show(out)
    json.dump(out, open("arch_revB.json", "w"), indent=1)
