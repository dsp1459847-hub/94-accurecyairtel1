import pandas as pd
import streamlit as st
from collections import Counter, defaultdict

st.set_page_config(layout="wide")
st.title("MAYA AI: Anchor & Sequence Mega-Merge Engine")
st.write("Yeh engine War/Tareekh ki jagah 'Gap Sequence' (kitne din chhodkar ank aa raha hai) aur aapke 'Anchor Rules' (0,9 ke baad kya) par focus karta hai.")

uploaded_file = st.file_uploader("Apni 0DSP0.xlsx ya CSV file upload karein", type=['csv', 'xlsx'])

# --- HELPER FUNCTIONS ---
def get_val_str(val):
    if pd.isna(val): return ""
    val = str(val).replace('.0', '').strip()
    if val in ['nan', 'XX', '']: return ""
    if len(val) == 1 and val.isdigit(): return '0' + val
    if len(val) >= 2 and val[:2].isdigit(): return val[:2]
    return ""

def get_rashi(d): return str((int(d) + 5) % 10) if d else None
def is_joda(val): return len(val) == 2 and val[0] == val[1]
def is_counting(val):
    if len(val) != 2: return False
    return abs(int(val[1]) - int(val[0])) == 1

# Aapke fixed ank (Anchor Rules)
FIXED_MAP = {'0': ['3','8','9','5'], '1': ['4','9','3','6'], '2': ['7','5','0'], 
             '3': ['0','9','5','8'], '4': ['1','9','6'], '5': ['0','3','8'],
             '6': ['1','4','9'], '7': ['2','0','5'], '8': ['0','3','5'], '9': ['0','4','1']}

# --- GAP / SEQUENCE DETECTOR ---
def get_sequence_boost(df, target_idx, shift):
    """
    Check karta hai ki pichle 20 din mein koi ank (0-9) ek fixed gap 
    (jaise 2, 3, ya 4 din chhodkar) aa raha hai kya?
    """
    history_last_20 = []
    # Index 1 is yesterday, 2 is day before, etc.
    for i in range(1, 21):
        if (target_idx - i) >= 0:
            val = get_val_str(df.iloc[target_idx - i][shift])
            history_last_20.append(val)
        else:
            history_last_20.append("")

    active_sequences = []
    boosted_digits = set()
    
    for digit in '0123456789':
        # Find all days ago this digit appeared
        days_ago_list = []
        for days_ago, val in enumerate(history_last_20, start=1):
            if digit in val:
                days_ago_list.append(days_ago)
                
        if len(days_ago_list) >= 2:
            # Check the gap between the most recent appearances
            gap1 = days_ago_list[0]
            gap2 = days_ago_list[1] - days_ago_list[0]
            
            # Agar dono gap same hain (yaani fixed chhodkar aa raha hai) 
            # aur aaj wahi gap pura ho raha hai!
            if gap1 == gap2 and gap1 > 1: # >1 means leaving at least 1 day in between
                active_sequences.append(f"Ank {digit} ({gap1-1} Din Chhodkar)")
                boosted_digits.add(digit)
                
            # Pattern of 3 occurrences (even stronger sequence)
            elif len(days_ago_list) >= 3:
                gap3 = days_ago_list[2] - days_ago_list[1]
                if gap2 == gap3 and gap1 == gap2:
                    active_sequences.append(f"Ank {digit} STRONG ({gap1-1} Din Chhodkar)")
                    boosted_digits.add(digit)

    return list(boosted_digits), list(set(active_sequences))

if uploaded_file is not None:
    if uploaded_file.name.endswith('.csv'):
        df = pd.read_csv(uploaded_file)
    else:
        df = pd.read_excel(uploaded_file)
        
    df = df.dropna(subset=['DATE'])
    df['DATE'] = pd.to_datetime(df['DATE'])
    df = df.sort_values('DATE').reset_index(drop=True)
    cols = ['DS', 'FD', 'GD', 'GL', 'DB', 'SG']

    st.markdown("### 📅 Tareekh Chunein")
    max_valid_date = df['DATE'].max().date()
    selected_date = st.date_input("INPUT (Kal) ki Tareekh:", value=max_valid_date, 
                                  min_value=df['DATE'].min().date(), max_value=max_valid_date)

    sel_date_pd = pd.to_datetime(selected_date)
    date_match = df[df['DATE'] == sel_date_pd]
    
    if date_match.empty:
        st.error("Sheet mein is date ka data nahi hai.")
    else:
        idx_kal = date_match.index[0]
        idx_parikshan = idx_kal + 1 if (idx_kal + 1) < len(df) else None
        
        if idx_kal < 20:
            st.warning("Sequence check karne ke liye kam se kam 20 din ki history chahiye.")
        else:
            with st.spinner("MAYA AI Sequence Gaps aur Anchor Patterns ko merge kar rahi hai..."):
                
                def run_anchor_sequence_scanner(target_idx, shift):
                    val_kal = get_val_str(df.iloc[target_idx-1][shift])
                    if not val_kal or len(val_kal) != 2: return [], [], []
                    
                    # 1. SEQUENCE DETECTOR
                    seq_digits, seq_messages = get_sequence_boost(df, target_idx, shift)
                    
                    # 2. ANCHOR & BASE RULE POOL
                    a, b = val_kal[0], val_kal[1]
                    rule_pool = set()
                    
                    p_a = FIXED_MAP.get(a, [a])
                    p_b = FIXED_MAP.get(b, [b])
                    for x in p_a:
                        for y in p_b:
                            rule_pool.add(f"{x}{y}")
                            
                    ra, rb = get_rashi(a), get_rashi(b)
                    if ra and rb:
                        rule_pool.update([f"{a}{rb}", f"{ra}{b}", f"{ra}{rb}"])
                        
                    # Add sequence digit anchors to rule pool (Massive Boost)
                    for sq_d in seq_digits:
                        sq_anchors = FIXED_MAP.get(sq_d, [sq_d])
                        for sq_a in sq_anchors:
                            for y in p_b: rule_pool.add(f"{sq_a}{y}")
                            for x in p_a: rule_pool.add(f"{x}{sq_a}")
                            rule_pool.add(f"{sq_d}{sq_a}") # Core sequence pair

                    # 3. PURE HISTORY FREQUENCY (Without Day/Date limits)
                    history_scores = defaultdict(float)
                    
                    trigs = set()
                    if is_joda(val_kal): trigs.add("Joda")
                    if is_counting(val_kal): trigs.add("Counting")
                    trigs.add(a); trigs.add(b)
                    
                    for i in range(2, target_idx):
                        h_kal = get_val_str(df.iloc[i-1][shift])
                        if not h_kal or len(h_kal) != 2: continue
                        
                        h_trigs = set()
                        if is_joda(h_kal): h_trigs.add("Joda")
                        if is_counting(h_kal): h_trigs.add("Counting")
                        h_trigs.add(h_kal[0]); h_trigs.add(h_kal[1])
                        
                        common_trigs = trigs.intersection(h_trigs)
                        
                        if common_trigs:
                            h_act = get_val_str(df.iloc[i][shift])
                            if h_act and len(h_act) == 2:
                                history_scores[h_act] += len(common_trigs)
                                
                    # 4. MASTER MERGE
                    final_scores = defaultdict(float)
                    avg_hist_score = sum(history_scores.values()) / max(1, len(history_scores)) if history_scores else 1.0
                    
                    for jodi, score in history_scores.items():
                        final_scores[jodi] = score
                        
                    for jodi in rule_pool:
                        # Anchors ko aur Sequence ko extra power
                        boost = 3.0
                        if jodi[0] in seq_digits or jodi[1] in seq_digits:
                            boost = 6.0 # Sequence wale ank ko Dugni Taaqat
                            
                        if jodi in final_scores:
                            final_scores[jodi] += (avg_hist_score * boost)
                        else:
                            final_scores[jodi] += (avg_hist_score * (boost / 2))
                            
                    top_vips = [x[0] for x in sorted(final_scores.items(), key=lambda x: x[1], reverse=True)[:30]]
                    
                    active_trigs = [f"Anchor {a}", f"Anchor {b}"]
                    if is_joda(val_kal): active_trigs.append("Joda")
                    if is_counting(val_kal): active_trigs.append("Counting")
                    
                    return top_vips, active_trigs, seq_messages

                # --- UI DISPLAY ---
                parikshan_date_str = df.iloc[idx_parikshan]['DATE'].strftime('%d-%m-%Y') if idx_parikshan is not None else "Data Pending"
                st.markdown("---")
                st.markdown(f"<h2 style='text-align:center; color:#0056b3;'>🎯 Parikshan Ka Din (Aaj): {parikshan_date_str}</h2>", unsafe_allow_html=True)
                
                grid_cols = st.columns(3)
                
                for i, shift in enumerate(cols):
                    with grid_cols[i % 3]:
                        st.markdown(f"<div style='background-color:#f8f9fa; padding:15px; border-radius:10px; border:1px solid #ccc; margin-bottom:20px; box-shadow: 2px 2px 8px rgba(0,0,0,0.1);'>", unsafe_allow_html=True)
                        st.markdown(f"<h4 style='text-align:center; color:#e0245e;'>🎰 {shift}</h4>", unsafe_allow_html=True)
                        
                        kal_val = get_val_str(df.iloc[idx_kal][shift])
                        parikshan_val = get_val_str(df.iloc[idx_parikshan][shift]) if idx_parikshan is not None else ""
                        target_idx = idx_parikshan if idx_parikshan is not None else idx_kal + 1
                        
                        final_vips, active_trigs, seq_msgs = run_anchor_sequence_scanner(target_idx, shift)
                        
                        st.write(f"**📥 Input (Kal):** {kal_val if kal_val else '-'}")
                        st.write(f"**🎯 Parikshan:** {parikshan_val if parikshan_val else 'Pending'}")
                        
                        # Trigger Display
                        if active_trigs:
                            st.markdown(f"<div style='font-size:12px; color:#004085; background-color:#cce5ff; padding:5px; border-radius:5px; margin-bottom:5px;'>🧩 <b>Base Triggers:</b> {' + '.join(active_trigs)}</div>", unsafe_allow_html=True)
                        
                        # Sequence Gap Display
                        if seq_msgs:
                            st.markdown(f"<div style='font-size:12px; color:#856404; background-color:#fff3cd; padding:5px; border-radius:5px; margin-bottom:10px; font-weight:bold;'>⚡ Sequence Hit: {' | '.join(seq_msgs)}</div>", unsafe_allow_html=True)
                            
                        if final_vips:
                            if parikshan_val in final_vips:
                                st.markdown(f"<div style='color:white; background-color:#28a745; padding:8px; border-radius:5px; font-weight:bold; text-align:center; margin-bottom:10px;'>✅ 100% PASS! ({parikshan_val})</div>", unsafe_allow_html=True)
                            elif parikshan_val:
                                st.markdown(f"<div style='color:white; background-color:#dc3545; padding:8px; border-radius:5px; font-weight:bold; text-align:center; margin-bottom:10px;'>❌ Miss</div>", unsafe_allow_html=True)
                                
                            st.write(f"**💎 Safe Anchored Jodis ({len(final_vips)}):**")
                            j_chunks = [final_vips[x:x+5] for x in range(0, len(final_vips), 5)]
                            for chunk in j_chunks:
                                st.code(" | ".join(chunk))
                        else:
                            st.warning("⚠️ Data incomplete hai.")
                            
                        st.markdown("</div>", unsafe_allow_html=True)

                st.markdown("---")
                st.subheader("📚 Pichle 11 Din Ka Tracker (Sequence & Anchor Logic)")
                
                def generate_html_table(history_slice):
                    html_table = '<table style="width:100%; text-align:center; border-collapse: collapse; font-size: 16px;">'
                    html_table += '<tr><th style="border:1px solid #ccc; padding:10px; background-color:#343a40; color:white;">Date</th>'
                    for c in cols: html_table += f'<th style="border:1px solid #ccc; padding:10px; background-color:#343a40; color:white;">{c}</th>'
                    html_table += '</tr>'
                    
                    for row_idx, row in history_slice.iterrows():
                        html_table += '<tr>'
                        html_table += f'<td style="border:1px solid #ccc; padding:10px; font-weight:bold; background-color:#f8f9fa;">{row["DATE"].strftime("%d-%m-%Y")}</td>'
                        
                        for c in cols:
                            actual_val = get_val_str(row[c])
                            if not actual_val:
                                html_table += f'<td style="border:1px solid #ccc; padding:10px; color:#aaa;">-</td>'
                                continue
                                
                            h_final, _, _ = run_anchor_sequence_scanner(row_idx, c)
                            
                            if actual_val in h_final:
                                html_table += f'<td style="border:2px solid #1e7e34; padding:10px; background-color:#d4edda; color:#155724; font-weight:bold; font-size: 18px;">{actual_val} ✅</td>'
                            else:
                                html_table += f'<td style="border:1px solid #ccc; padding:10px; color:#333;">{actual_val}</td>'
                                
                        html_table += '</tr>'
                    html_table += '</table>'
                    return html_table

                parikshan_date_pd = sel_date_pd + pd.Timedelta(days=1)
                df_seq = df[df['DATE'] <= parikshan_date_pd].tail(11).copy()
                st.markdown(generate_html_table(df_seq), unsafe_allow_html=True)

else:
    st.info("Kripya engine chalane ke liye 0DSP0 sheet upload karein.")
  
