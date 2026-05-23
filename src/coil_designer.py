"""Interactive cooling-coil sizing calculator for AWG/HVAC design.

Supports two workflows:
1. Direct-expansion coil sizing using Simpson's rule.
2. Chilled-water coil sizing using the overall LMTD method.
"""

import math
import sys

try:
    import psychrolib
    psychrolib.SetUnitSystem(psychrolib.SI)
    USE_LIB = True
except ImportError:
    USE_LIB = False
    print("Notice: 'psychrolib' not found. Using internal math engine.")

class PsychroEngine:
    def __init__(self, pressure=101325):
        self.P = pressure

    def get_sat_vapor_pressure(self, t):
        if t < -100: return 0
        return 610.78 * math.exp((17.27 * t) / (t + 237.3))

    def get_state(self, dbt, rh_percent=None, wbt_sat=None):
        if wbt_sat is not None:
            p_sat_wb = self.get_sat_vapor_pressure(wbt_sat)
            w = 0.622 * p_sat_wb / (self.P - p_sat_wb)
            h = 1006 * wbt_sat + w * (2501000 + 1860 * wbt_sat)
            v = (287.058 * (wbt_sat + 273.15)) / (self.P - p_sat_wb)
            return {"h": h/1000.0, "v": v, "w": w}
        else:
            rh = rh_percent / 100.0
            p_sat = self.get_sat_vapor_pressure(dbt)
            pv = rh * p_sat
            w = 0.622 * pv / (self.P - pv)
            h = 1006 * dbt + w * (2501000 + 1860 * dbt)
            v = (287.058 * (dbt + 273.15)) / (self.P - pv)
            return {"h": h/1000.0, "v": v, "w": w}

def get_air_state_wrapper(dbt, rh=None, wbt=None):
    if USE_LIB:
        if wbt is not None:
            w = psychrolib.GetSatHumRatio(wbt, 101325)
            h = psychrolib.GetMoistAirEnthalpy(wbt, w) / 1000.0
            v = psychrolib.GetMoistAirVolume(wbt, w, 101325)
            return {"h": h, "v": v, "w": w}
        else:
            w = psychrolib.GetHumRatioFromRelHum(dbt, rh/100.0, 101325)
            h = psychrolib.GetMoistAirEnthalpy(dbt, w) / 1000.0
            v = psychrolib.GetMoistAirVolume(dbt, w, 101325)
            return {"h": h, "v": v, "w": w}
    else:
        eng = PsychroEngine()
        return eng.get_state(dbt, rh_percent=rh, wbt_sat=wbt)

def get_fresh_input(prompt_text):
    while True:
        try:
            val = input(f"{prompt_text}: ")
            return float(val)
        except ValueError:
            print("  >> Error: Please enter a valid number.")

def calc_air_side_parameters(velocity_m_s, tube_od_mm=15.8):

    print("\nGenerating Air-Side Coefficients")

    #Calculate fg (Sensible Heat Transfer Coeff - dry)
    # Correlation: Nu = C * Re^n
    # fg approx 38 to 40 * FaceVel^0.6 (Based on Ex 20.1 data fitting)
    fg_calc = 39.0 * (velocity_m_s ** 0.6)

    # Ask for Fin details to calculate Efficiency
    # If user just presses enter, use standard values
    try:
        fin_tk_mm = float(input(f"  > Fin Thickness (mm) [Default 0.233]: ") or 0.233)
        tube_spacing_mm = float(input(f"  > Vertical Tube Spacing (mm) [Default 38.1]: ") or 38.1)
        k_fin = 201.0 # Aluminum

        # Calculate Fin Efficiency
        # Fin Height approximation (L)
        L = (tube_spacing_mm - tube_od_mm) / 2.0 / 1000.0 # meters
        t = fin_tk_mm / 1000.0 # meters

        # Parameter m = sqrt(2*h / k*t)
        m = math.sqrt((2 * fg_calc) / (k_fin * t))

        # Efficiency of Fin (eta_f) = tanh(mL) / mL
        phi = m * L
        eta_fin = math.tanh(phi) / phi

        # Surface Efficiency (eta_s) = 1 - (Af/At)*(1 - eta_f)
        # Assume Fin Area is 90% of total area
        ratio_Af_At = 0.90
        eta_surface = 1.0 - ratio_Af_At * (1.0 - eta_fin)

    except:
        print("  > Using defaults for efficiency calculation...")
        eta_surface = 0.92 # Default from textbook

    print(f"  > Calculated fg (Air Coeff): {fg_calc:.2f} W/m^2.K")
    print(f"  > Calculated Surface Eff (eta): {eta_surface:.3f}")

    # For wet surface (fg'), it is often approximated as the same as dry fg
    # in U-value summation methods (unless specific Lewis factor requested).
    fg_prime = fg_calc

    return fg_calc, fg_prime, eta_surface

#Simpson's rule
def solve_surface_temp(current_h, t_ref, slope_constant):
    low = t_ref
    high = 50.0
    best_ts = t_ref
    best_hs = 0
    for _ in range(30):
        mid = (low + high) / 2
        state = get_air_state_wrapper(mid, wbt=mid)
        h_s_mid = state["h"]
        denom = mid - t_ref
        if denom == 0: denom = 0.0001
        lhs = (current_h - h_s_mid) / denom
        if lhs > slope_constant:
            low = mid
        else:
            high = mid
        best_ts = mid
        best_hs = h_s_mid
    return best_ts, best_hs

def solve_simpsons_method():
    print("\nMethod A: Simpson's Rule (DX Coil Design)")
    vol_flow = get_fresh_input("Air Vol Flow Rate (m^3/s)")
    dbt_in   = get_fresh_input("Inlet Dry Bulb Temp ( C)")
    rh_in    = get_fresh_input("Inlet Relative Humidity (%)")
    t_ref    = get_fresh_input("Refrigerant Temperature ( C)")

    # Calculate Face Velocity for fg calculation
    print("\nGeometry for Coefficients")
    face_vel_guess = get_fresh_input("Face Velocity (m/s)")

    # fg
    fg, fg_prime, eta = calc_air_side_parameters(face_vel_guess)

    fg = get_fresh_input("Air side coefficient fg")
    h_air = fg # Assign to h_air variable

    u_ref    = get_fresh_input("Ref-side coefficient (U_ref) (W/m^2.K)")
    area_row = get_fresh_input("Surface Area per Row (m^2)")
    wb_out   = get_fresh_input("Target Outlet Wet Bulb ( C)")

    inlet = get_air_state_wrapper(dbt_in, rh=rh_in)
    h1, v1 = inlet["h"], inlet["v"]
    outlet = get_air_state_wrapper(wb_out, wbt=wb_out)
    h2 = outlet["h"]
    m_a = vol_flow / v1

    # Specific heat and Lewis Number constants from textbook
    k_w = h_air / (1021.6 * 0.893)
    slope = u_ref / (1000 * k_w)

    print(f"\nInlet h: {h1:.2f} | Outlet h: {h2:.2f} kJ/kg")
    if h2 >= h1: return print("Error: Cooling coil requires Outlet h < Inlet h")

    num_steps = 6
    step_size = (h1 - h2) / num_steps
    simpsons_weights = [1, 4, 2, 4, 2, 4, 1]

    print("\n Integration:")
    print(f"{'h':<8} | {'ts':<8} | {'hs':<8} | {'1/(h-hs)':<10} | {'Wt'}")
    print("-" * 55)

    sum_product = 0.0
    for i in range(num_steps + 1):
        h_curr = h1 - (i * step_size)
        t_s, h_s = solve_surface_temp(h_curr, t_ref, slope)
        diff = h_curr - h_s
        y_val = 1.0 / diff if diff != 0 else 0
        weight = simpsons_weights[i]
        sum_product += (y_val * weight)
        print(f"{h_curr:<8.2f} | {t_s:<8.2f} | {h_s:<8.2f} | {y_val:<10.4f} | {weight}")

    integral = (step_size / 3.0) * sum_product
    total_area = (m_a / k_w) * integral
    rows = total_area / area_row

    print(f"\nTotal Area: {total_area:.2f} m2 | Rows: {rows:.3f} ({math.ceil(rows)})")


#LMTD Method
def solve_lmtd_method():
    print("\nDesign of Chilled-Water Coil-Overall LMTD Method")

    #Load & Air Flow
    q_load = get_fresh_input("Grand Total Heat / Load (kW)")
    print("  (Type 1 for m3/s, 2 for CMM)")
    if get_fresh_input("  Flow Unit Selection") == 2:
        flow_m3s = get_fresh_input("Air Volume Flow Rate (CMM)") / 60.0
    else:
        flow_m3s = get_fresh_input("Air Volume Flow Rate (m^3/s)")

    # Temperatures
    t_air_in = get_fresh_input("Entering Air Temp ( C)")
    t_air_out = get_fresh_input("Leaving Air Temp ( C)")
    t_water_in = get_fresh_input("Entering Water Temp ( C)")
    t_water_out = get_fresh_input("Leaving Water Temp ( C)")

    #Tube Geometry Inputs
    print("\nTube Details")
    d_out_mm = get_fresh_input("Tube OD (Do) in mm ")
    d_in_mm = get_fresh_input("Tube ID (Din) in mm ")
    num_circuits = get_fresh_input("Number of Water Circuits ")

    #Water Side Physics (Re, FD, FH)
    print("\n Calculating Water Side Properties")

    # Water Flow Rate (Mass)
    cp_water = 4.186 # kJ/kgK
    water_dt = t_water_out - t_water_in
    if water_dt <= 0: water_dt = 5.0
    m_water_kg_s = q_load / (cp_water * water_dt)

    # Velocity
    rho_water = 999.7
    mu_water = 0.001307
    k_water = 0.58
    pr_water = 9.5

    d_in_m = d_in_mm / 1000.0
    area_xs_tube = math.pi * (d_in_m/2)**2
    total_flow_area = area_xs_tube * num_circuits

    water_velocity = (m_water_kg_s / rho_water) / total_flow_area

    # Reynolds Number
    re_num = (rho_water * water_velocity * d_in_m) / mu_water

    # Nusselt / Heat Transfer
    nusselt = 0.023 * (re_num**0.8) * (pr_water**0.4)
    h_water_calc = (nusselt * k_water) / d_in_m

    print(f"  > Water Velocity  : {water_velocity:.2f} m/s")
    print(f"  > Reynolds No (Re): {re_num:.0f}")
    print(f"  > Calc. Coeff (fi): {h_water_calc:.2f} W/m2K")

    #U-Value Calculation
    print("\n--- Overall U Value ---")
    print("1. Calculate U automatically (Auto fg, fg', efficiency)")
    print("2. Enter Manual U Value")
    u_choice = input("Select (1 or 2): ")

    # Ask for Face Velocity needed for Geometry & Coefficients
    face_vel = get_fresh_input("Assumed Face Velocity (m/s) [Assumed 2.5 in tb]")

    if u_choice == '1':
        # Auto calculate fg and fg'
        fg, fg_prime, eta_fin_surf = calc_air_side_parameters(face_vel, tube_od_mm=d_out_mm)

        h_water = h_water_calc
        r_foul  = get_fresh_input("  Fouling Factor")

        # Area Ratio
        print("  Enter Ratio At/Ai (Total Outside Area / Inside Tube Area)")
        ratio_at_ai = get_fresh_input("  Ratio At/Ai")


        # 1/Ut = 1/(eta * fg') + (1/fi)*(At/Ai) + Rf*(At/Ai)

        term_air = 1.0 / (eta_fin_surf * fg_prime)
        term_water = (1.0 / h_water) * ratio_at_ai
        term_foul = r_foul * ratio_at_ai

        u_val = 1.0 / (term_air + term_water + term_foul)
        print(f"Final Calculated U_t: {u_val:.2f} W/m2K")
    else:
        u_val = get_fresh_input("Enter Overall U Value (W/m^2.K)")

    # --- 6. Final Loop (Area & Rows) ---
    print("\n--- Geometry for Rows ---")
    ratio_at_fa = get_fresh_input("Ratio At/FA (Outside Area / Face Area)")

    face_area = flow_m3s / face_vel

    # LMTD
    dt1 = t_air_in - t_water_out
    dt2 = t_air_out - t_water_in
    if dt1 <= 0 or dt2 <= 0:
        lmtd = 0
        print("Error: Temperature Cross.")
    elif abs(dt1 - dt2) < 0.1:
        lmtd = dt1
    else:
        lmtd = (dt1 - dt2) / math.log(dt1 / dt2)

    if lmtd > 0:
        q_watts = q_load * 1000.0
        area_req = q_watts / (u_val * lmtd)
        area_per_row = face_area * ratio_at_fa
        num_rows = area_req / area_per_row
    else:
        area_req = 0
        num_rows = 0

    print("\n" + "="*40)
    print("Final Results")
    print("="*40)
    print(f"LMTD               : {lmtd:.2f} deg C")
    print(f"Water Velocity     : {water_velocity:.2f} m/s")
    print(f"Air-Side Coeff (fg): {fg:.2f} W/m2K")
    print(f"Surface Eff (eta)  : {eta_fin_surf:.3f}")
    print(f"Overall U          : {u_val:.2f} W/m2K")
    print("-" * 40)
    print(f"Total Area Req     : {area_req:.2f} m2")
    print(f"Calculated Rows    : {num_rows:.3f}")
    print(f"Rounded Rows       : {math.ceil(num_rows)}")
    print("="*40)

def main():
    print("Coil Designer")
    print("1. DX Coil coefficient given (Simpson's Rule)")
    print("2. DX Coil coefficient not given (LMTD)")

    c = input("Select: ")
    if c == '1':
        solve_simpsons_method()
    elif c == '2':
        solve_lmtd_method()
    else:
        print("Invalid selection. Choose 1 or 2.")


if __name__ == "__main__":
    main()
