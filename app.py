"""Dashboard M4 - Data Pemain FIFA 18-25 (Streamlit + Plotly).
Jalankan: streamlit run app.py
"""
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

BIRU, JINGGA, ABU = "#0072B2", "#D55E00", "#555555"   # Okabe-Ito, aman buta warna
st.set_page_config(page_title="Dashboard FIFA 18-25", layout="wide")


def angka(x, d=2):
    """Format angka gaya Indonesia: 28.436 / 77,32"""
    return f"{x:,.{d}f}".translate(str.maketrans(",.", ".,"))


@st.cache_data
def muat():
    df = pd.read_csv(Path(__file__).parent / "data_dashboard.csv")
    n = df.groupby(["fifa_version", "league_name"]).size().unstack(fill_value=0)
    konsisten = n.columns[(n >= 100).all()].tolist()   # liga dgn >=100 entri di SETIAP versi
    return df, konsisten


df, LIGA_KONSISTEN = muat()


def tata(fig, h=380):
    fig.update_layout(height=h, margin=dict(l=10, r=10, t=40, b=10), font=dict(size=12),
                      title=dict(font=dict(size=15)), plot_bgcolor="white", paper_bgcolor="white",
                      legend=dict(orientation="h", y=-0.2))
    fig.update_xaxes(gridcolor="#E5E5E5"); fig.update_yaxes(gridcolor="#E5E5E5")
    return fig


# ---------------- Sidebar: filter berlaku ke semua grafik ----------------
st.sidebar.header("Filter")
versi = st.sidebar.multiselect("Versi FIFA", sorted(df.fifa_version.unique()), default=sorted(df.fifa_version.unique()),
                               format_func=lambda v: f"FIFA {v}")
liga = st.sidebar.multiselect("Liga", sorted(df.league_name.unique()), default=sorted(df.league_name.unique()))
posisi = st.sidebar.multiselect("Posisi", sorted(df.pos.unique()), default=sorted(df.pos.unique()))
min_n = st.sidebar.slider("Minimal entri per liga (G5)", 1, 300, 100, step=10)

f = df[df.fifa_version.isin(versi) & df.league_name.isin(liga) & df.pos.isin(posisi)]
st.sidebar.metric("Entri setelah filter", f"{len(f):,}".replace(",", "."))
st.sidebar.caption(f"dari {len(df):,} entri".replace(",", "."))
st.sidebar.caption("Satu baris = satu entri pemain pada satu versi FIFA, bukan pemain unik.")

st.title("Dashboard Data Pemain FIFA 18 – FIFA 25")
st.caption("Visualisasi Data (261851731) Kelas B. Sumber: FIFA & IRL Soccer Player Data (03_Dataset_Cleaned.csv).")

if f.empty:
    st.warning("Tidak ada data untuk kombinasi filter ini. Longgarkan filter di sebelah kiri.")
    st.stop()
if len(f) < 100:
    st.info(f"Hanya {len(f)} entri setelah filter; hasil grafik kurang stabil.")

# ---------------- Angka ringkas ----------------
rho = f.value_eur.corr(f.wage_eur, method="spearman") if len(f) >= 30 else np.nan
modus = int(f.age_fifa.mode().iloc[0])
k1, k2, k3, k4 = st.columns(4)
k1.metric("Jumlah entri", f"{len(f):,}".replace(",", "."))
k2.metric("Rata-rata rating (overall)", angka(f.overall.mean()))
k3.metric("Korelasi Spearman nilai–gaji", angka(rho, 3) if pd.notna(rho) else "-")
k4.metric("Usia paling sering", f"{modus} tahun")

# ---------------- G1 + G5 ----------------
c1, c2 = st.columns(2)
with c1:
    g1 = f.groupby("fifa_version").agg(rata=("overall", "mean"), n=("overall", "size")).reset_index()
    fk = f[f.league_name.isin(LIGA_KONSISTEN)].groupby("fifa_version").agg(rata=("overall", "mean"), n=("overall", "size")).reset_index()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=g1.fifa_version, y=g1.rata, mode="lines+markers+text", name="Semua liga terpilih",
                             text=[angka(v) for v in g1.rata], textposition="top center", line=dict(color=BIRU, width=3),
                             marker=dict(size=9), customdata=g1.n,
                             hovertemplate="FIFA %{x}<br>Rata-rata: %{y:.2f}<br>n = %{customdata}<extra></extra>"))
    if len(fk):
        fig.add_trace(go.Scatter(x=fk.fifa_version, y=fk.rata, mode="lines+markers", name="6 liga yang ada di semua versi",
                                 line=dict(color=JINGGA, width=3, dash="dash"), marker=dict(size=9, symbol="square"),
                                 customdata=fk.n, hovertemplate="FIFA %{x}<br>Rata-rata: %{y:.2f}<br>n = %{customdata}<extra></extra>"))
    fig.update_xaxes(tickmode="array", tickvals=g1.fifa_version, ticktext=[f"FIFA {v}" for v in g1.fifa_version], title="Versi FIFA")
    fig.update_yaxes(title="Rata-rata overall (poin rating)")
    tata(fig).update_layout(title="G1. Tren rata-rata rating antarversi")
    st.plotly_chart(fig, width="stretch")
    st.caption("Sumbu Y tidak dimulai dari 0 (menyesuaikan data). FIFA 25 hanya memuat 7 liga (tanpa Super Lig, Liga Portugal, "
               "Jupiler Pro League), jadi kenaikannya sebagian karena komposisi liga. Garis putus-putus membandingkan 6 liga yang sama di semua versi.")

with c2:
    g5 = f.groupby("league_name").agg(rata=("overall", "mean"), n=("overall", "size"))
    g5 = g5[g5.n >= min_n].sort_values("rata")
    if g5.empty:
        st.info("Tidak ada liga yang memenuhi syarat minimal entri.")
    else:
        warna = [JINGGA if i == g5.rata.idxmax() else BIRU for i in g5.index]
        fig = go.Figure(go.Bar(x=g5.rata, y=g5.index, orientation="h", marker_color=warna,
                               text=[f"{angka(r)}  (n={angka(n,0)})" for r, n in zip(g5.rata, g5.n)],
                               textposition="outside", cliponaxis=False,
                               hovertemplate="%{y}<br>Rata-rata: %{x:.2f}<extra></extra>"))
        fig.update_xaxes(range=[0, 100], title="Rata-rata overall (poin rating)")
        tata(fig).update_layout(title=f"G5. Rata-rata rating antarliga (minimal {min_n} entri)")
        st.plotly_chart(fig, width="stretch")
        st.caption(f"Sumbu mulai dari 0. Hanya liga dengan minimal {min_n} entri; ukuran dan komposisi tiap liga berbeda, "
                   "dan rating adalah penilaian gim, bukan ukuran resmi kualitas liga.")

# ---------------- G2 ----------------
urut = f.groupby("pos").overall.agg(["median", "mean"]).sort_values(["median", "mean"], ascending=False).index.tolist()
cnt = f.pos.value_counts()
fig = px.box(f, x="pos", y="overall", category_orders={"pos": urut}, color_discrete_sequence=["#9CC7E4"], points="outliers")
fig.update_traces(fillcolor="#9CC7E4", line=dict(color="#1B1B1B"), marker=dict(color=BIRU, size=3, opacity=.5))
fig.update_xaxes(title="Kelompok posisi (urut median tertinggi)", ticktext=[f"{p}<br>n={angka(cnt[p],0)}" for p in urut], tickvals=urut)
fig.update_yaxes(title="Overall (poin rating)")
tata(fig, 400).update_layout(title="G2. Sebaran rating per kelompok posisi")
st.plotly_chart(fig, width="stretch")
st.caption("GK = kiper, DF = bek, MF = gelandang, FW = penyerang; label ganda = dua peran. Outlier tidak dibuang.")

# ---------------- G3 + G4 ----------------
c3, c4 = st.columns(2)
with c3:
    s = f.sample(min(len(f), 15000), random_state=1) if len(f) > 15000 else f
    fig = go.Figure(go.Scattergl(x=s.value_eur, y=s.wage_eur, mode="markers", name="Entri pemain",
                                 marker=dict(color=BIRU, size=4, opacity=.15), text=s.short_name + " (FIFA " + s.fifa_version.astype(str) + ")",
                                 hovertemplate="%{text}<br>Nilai: €%{x:,.0f}<br>Gaji/minggu: €%{y:,.0f}<extra></extra>"))
    if len(f) >= 200:
        tepi = np.logspace(np.log10(f.value_eur.min()), np.log10(f.value_eur.max()), 16)
        b = f.groupby(pd.cut(f.value_eur, tepi, include_lowest=True), observed=True).agg(x=("value_eur", "median"), y=("wage_eur", "median"), n=("wage_eur", "size"))
        b = b[b.n >= 50]
        if len(b) > 1:
            fig.add_trace(go.Scatter(x=b.x, y=b.y, mode="lines+markers", name="Median gaji per kelompok nilai",
                                     line=dict(color=JINGGA, width=3), marker=dict(symbol="diamond", size=8)))
    fig.update_xaxes(type="log", title="Nilai pasar (euro, skala log)"); fig.update_yaxes(type="log", title="Gaji per minggu (euro, skala log)")
    tata(fig).update_layout(title=f"G3. Nilai pasar vs gaji (Spearman ρ = {angka(rho)})" if pd.notna(rho) else "G3. Nilai pasar vs gaji")
    st.plotly_chart(fig, width="stretch")
    st.caption("Skala log karena data miring ke kanan; Spearman dipakai karena data miring. Korelasi bukan bukti sebab-akibat."
               + (" Titik yang tampil adalah sampel acak 15.000 entri agar cepat; korelasi dihitung dari semua entri terfilter." if len(f) > 15000 else ""))

with c4:
    g4 = f.age_fifa.value_counts().sort_index()
    fig = go.Figure(go.Bar(x=g4.index, y=g4.values, marker_color=[JINGGA if i == modus else BIRU for i in g4.index],
                           hovertemplate="Usia %{x}<br>%{y} entri<extra></extra>"))
    fig.add_annotation(x=modus, y=g4.max(), text=f"Usia {modus}: {angka(g4.max(),0)} entri", showarrow=True, ax=60, ay=-10)
    fig.update_xaxes(title="Usia (tahun)", dtick=2); fig.update_yaxes(title="Jumlah entri pemain", rangemode="tozero")
    tata(fig).update_layout(title="G4. Distribusi usia (1 batang = 1 usia)")
    st.plotly_chart(fig, width="stretch")
    st.caption(f"Median {f.age_fifa.median():.0f} tahun, rata-rata {angka(f.age_fifa.mean())} tahun. Ini distribusi entri, bukan pemain unik.")

with st.expander("Catatan data dan keterbatasan"):
    st.markdown("""
- Data: 28.436 entri pemain FIFA 18–25 dari 10 liga, hasil cleaning M2 (tidak ada data dibuang).
- Satu pemain bisa muncul di beberapa versi, jadi entri tidak independen.
- Pada FIFA 25 tiga liga tidak ada; di FIFA 22 hanya ada 15 entri MLS.
- Rating dan nilai pasar adalah penilaian gim, bukan ukuran resmi.
""")
