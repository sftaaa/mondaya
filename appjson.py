import streamlit as st
import pandas as pd
import plotly.express as px
import requests
from datetime import datetime

# --- URL JSON dari Google Apps Script ---
json_url = "https://script.google.com/macros/s/AKfycbyJgS_nkBZ05_0dv4uMiS1W3SStmkJr8GhL5S3xUdI9EBOlPGyhkj5T1tJkwRhmKM74TQ/exec"

# --- Load JSON ---
@st.cache_data
def load_json():
    try:
        response = requests.get(json_url)
        data = response.json()
        df = pd.DataFrame(data)

        # Konversi waktus
        df['Waktu'] = pd.to_datetime(df['Waktu'], errors='coerce')
        df = df.dropna(subset=['Waktu'])

        # Kolom numerik target
        kolom_numerik = [
            "Tegangan (V)", "Arus (A)", "Daya Aktif (W)", "Energi (kWh)",
            "Frekuensi (Hz)", "Faktor Daya", "Daya Reaktif (VAR)", "Daya Semu (VA)"
        ]

        # Bersihkan dan konversi kolom numerik
        for col in kolom_numerik:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0.0)
            else:
                df[col] = 0.0

        # Hitung ulang Daya Semu (VA) jika kolomnya kosong
        if "Daya Semu (VA)" in df.columns:
            df["Daya Semu (VA)"] = (
                df["Daya Aktif (W)"]**2 + df["Daya Reaktif (VAR)"]**2
            )**0.5

        return df
    except Exception as e:
        st.error(f"Gagal memuat data JSON: {e}")
        return pd.DataFrame()

# --- End Load JSON ---

# --- UI Sidebar ---
st.sidebar.image("https://img.icons8.com/fluency/48/flash.png", width=30)
st.sidebar.markdown("## **Volcity**")

menu = st.sidebar.radio("Navigasi", ["Grafik", "Tabel"])

source = st.sidebar.selectbox("Pilih Sumber Data", ["Spreadsheet"])

# --- Load Data Berdasarkan Pilihan ---
if source == "Spreadsheet":
    df = load_json()

    # TAMBAHKAN DEBUGGING SETELAH LOAD
    if df.empty:
        st.warning("⚠️ Website Offline sedang dalam Perbaikan.")
    else:
        st.markdown("###  🚄 Monitoring Solar Cell Online")
# --- End Load Data ---

# --- Normalisasi kolom Jenis --- (agar tidak error kalau tidak ada kolomnya)
if 'Jenis' not in df.columns:
    df['Jenis'] = "Tidak Diketahui"

# --- Filter Jenis AC/DC ---
jenis_opsi = ["Gabungan (AC dan DC)", "AC", "DC"]
jenis_terpilih = st.sidebar.selectbox("Pilih Jenis", jenis_opsi)

if jenis_terpilih != "Gabungan (AC dan DC)":
    df = df[df["Jenis"].astype(str).str.upper().str.contains(jenis_terpilih)]

# Inisialisasi numeric_cols untuk seluruh data
numeric_cols = df.select_dtypes(include='number').columns.tolist()


# --- Header ---
st.title("Monitoring Daya Listrik Solar Cell")

# --- Status Terkini ---
st.subheader("Status Terkini")
if df.empty:
    st.warning("⚠️ Data kosong. Pastikan Script Code berisi data yang valid.")
else:
    latest = df.sort_values('Waktu', ascending=False).iloc[0]
    col1, col2, col3 = st.columns(3)
    col4, col5, col6 = st.columns(3)
    col7, col8, col9 = st.columns(3)

    col1.metric("Waktu", latest["Waktu"].strftime('%H:%M:%S'))
    col2.metric("Jenis", latest.get("Jenis", "Tidak Ada"))
    col3.metric("Tegangan (V)", f"{latest.get('Tegangan (V)', 0):.2f}")
    col4.metric("Arus (A)", f"{latest.get('Arus (A)', 0):.2f}")
    col5.metric("Daya Aktif (W)", f"{latest.get('Daya Aktif (W)', 0):.2f}")
    col6.metric("Energi (kWh)", f"{latest.get('Energi Aktif (kWh)', 0):.2f}")
    col7.metric("Frekuensi (Hz)", f"{latest.get('Frekuensi (Hz)', 0):.2f}")
    col8.metric("Faktor Daya", f"{latest.get('Faktor Daya', 0):.2f}")
    col9.metric("Daya Reaktif (VAR)", f"{latest.get('Daya Reaktif (VAR)', 0):.2f}")



# --- Halaman Grafik ---
if menu == "Grafik":
    st.subheader("Grafik Parameter")
    
    tanggal = st.date_input("Pilih Tanggal", datetime.today())

    df_filtered = pd.DataFrame()

    if 'Waktu' not in df.columns:
        st.warning("⚠️ Kolom 'Waktu' tidak ditemukan dalam data.")
    elif df.empty:
        st.warning("⚠️ Data kosong.")
    else:
        df_filtered = df[df['Waktu'].dt.date == tanggal]
        if df_filtered.empty:
            st.warning("Tidak ada data pada tanggal tersebut.")
        else:
            st.dataframe(df_filtered)

    if df_filtered.empty:
        st.warning("Tidak ada data pada tanggal tersebut.")
    else:
        numeric_cols = df_filtered.select_dtypes(include='number').columns.tolist()
        param = st.selectbox("Pilih Parameter", numeric_cols)
        fig = px.line(
            df_filtered,
            x="Waktu",
            y=param,
            color="Jenis",  # garis dibedakan berdasarkan Jenis
            markers=True,
            title=f"{param} pada Tanggal {tanggal.strftime('%Y-%m-%d')}")
        fig.update_layout(xaxis_title="Waktu", yaxis_title=param)
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Top 5 Waktu Penggunaan Daya Aktif")
        if "Daya Aktif (W)" in df_filtered.columns:
            top5 = df_filtered.sort_values("Daya Aktif (W)", ascending=False).head(5)
            st.table(top5[["Waktu", "Daya Aktif (W)"]])
        elif "Daya Aktif (W)" in df_filtered.columns == 0:
            st.info("Kolom 'Daya Aktif (W)' tidak tersedia.")

    st.subheader("Grafik Historis Harian / Mingguan / Bulanan")

    # Pastikan df dan numeric_cols tersedia
    if 'df' not in globals():
        st.error("DataFrame `df` tidak ditemukan. Pastikan data sudah dimuat.")
        st.stop()

    if 'numeric_cols' not in globals():
        st.error("Daftar kolom numerik `numeric_cols` tidak ditemukan.")
        st.stop()

    df = df.copy()

    if not numeric_cols:
        st.warning("⚠️ Tidak ada kolom numerik yang tersedia untuk grafik historis.")
        parameter = None
    else:
        pilihan_agg = st.selectbox(
            "Pilih Agregasi",
            ["Harian", "Mingguan", "Bulanan"],
            key="agg_select",
        )

        default_index = numeric_cols.index("Tegangan (V)") if "Tegangan (V)" in numeric_cols else 0
        parameter = st.selectbox(
            "Pilih Parameter",
            numeric_cols,
            index=default_index,
            key=f"parameter_select_{pilihan_agg}"
        )

        if "Waktu" not in df.columns:
            st.warning("⚠️ Kolom 'Waktu' tidak ditemukan dalam data.")
        else:
            df['Waktu'] = pd.to_datetime(df['Waktu'], errors='coerce')
            df = df.dropna(subset=['Waktu'])

            if df.empty:
                st.warning("⚠️ Data kosong setelah konversi waktu.")
            else:
                # Rentang tanggal selectable (masih mempertahankan kontrol user)
                min_date = df['Waktu'].dt.date.min()
                max_date = df['Waktu'].dt.date.max()
                tanggal_mulai, tanggal_selesai = st.date_input(
                    "Pilih rentang tanggal",
                    value=(min_date, max_date),
                    min_value=min_date,
                    max_value=max_date,
                    key="range_date_picker"
                )

                # Filter berdasarkan rentang tanggal (termasuk seluruh hari)
                mask = (df['Waktu'].dt.date >= tanggal_mulai) & (df['Waktu'].dt.date <= tanggal_selesai)
                df = df.loc[mask]
                if df.empty:
                    st.warning("⚠️ Tidak ada data dalam rentang tanggal yang dipilih.")
                else:
                    # Definisikan periode sesuai pilihan
                    # Harian: tanggal
                    df['Harian'] = df['Waktu'].dt.to_period('D').dt.start_time.dt.date
                    # Mingguan: minggu dimulai Senin
                    df['Mingguan'] = (df['Waktu'] - pd.to_timedelta(df['Waktu'].dt.weekday, unit='d')).dt.date
                    # Bulanan: tanggal pertama tiap bulan
                    df['Bulanan'] = df['Waktu'].dt.to_period('M').dt.start_time.dt.date

                    if parameter and parameter in df.columns:
                        if 'Jenis' not in df.columns:
                            df['Jenis'] = 'Semua'

                        period_col_map = {
                            "Harian": "Harian",
                            "Mingguan": "Mingguan",
                            "Bulanan": "Bulanan"
                        }
                        periode = period_col_map.get(pilihan_agg, "Harian")

                        # Grouping: rata-rata + jumlah sampel
                        df_group = (
                            df
                            .groupby([periode, 'Jenis'], dropna=False)[parameter]
                            .agg(['mean', 'count'])
                            .reset_index()
                            .rename(columns={'mean': parameter, 'count': 'Jumlah Sampel'})
                        )

                        # Judul dan label sumbu
                        title_map = {
                            "Harian": f"Rata-rata {parameter} per Hari (sampai waktu sekarang untuk hari ini)",
                            "Mingguan": f"Rata-rata {parameter} per Minggu (minggu berjalan sampai sekarang)",
                            "Bulanan": f"Rata-rata {parameter} per Bulan (bulan berjalan sampai sekarang)",
                        }
                        x_title_map = {
                            "Harian": "Hari",
                            "Mingguan": "Minggu (mulai Senin)",
                            "Bulanan": "Bulan",
                        }

                        fig_hist = px.line(
                            df_group,
                            x=periode,
                            y=parameter,
                            color='Jenis',
                            title=title_map.get(pilihan_agg, ""),
                            markers=True,
                            hover_data={
                                parameter: ':.2f',
                                'Jumlah Sampel': True,
                                periode: False,
                                'Jenis': False
                            }
                        )
                        fig_hist.update_layout(
                            xaxis_title=x_title_map.get(pilihan_agg, periode),
                            yaxis_title=parameter,
                            legend_title="Jenis"
                        )
                        st.plotly_chart(fig_hist, use_container_width=True)

                        with st.expander("Lihat data agregasi mentah"):
                            st.dataframe(df_group.sort_values(by=[periode, 'Jenis']))
                    else:
                        st.warning("⚠️ Parameter tidak valid atau tidak ditemukan dalam data.")

    st.subheader("Komposisi Daya atau Energi per Jenis")

    pilihan_pie = st.selectbox("Pilih Parameter Komposisi", ["Daya Aktif (W)", "Energi (kWh)", "Daya Semu (VA)", "Daya Reaktif (VAR)"])

    # Agregasi total untuk masing-masing jenis
    df_pie = df.groupby("Jenis")[pilihan_pie].sum().reset_index()

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Pie Chart**")
        fig_pie = px.pie(df_pie, names="Jenis", values=pilihan_pie,
                         title=f"Distribusi {pilihan_pie} per Jenis", hole=0.3)
        st.plotly_chart(fig_pie, use_container_width=True)

    with col2:
        st.markdown("**Bar Chart**")
        fig_bar = px.bar(df_pie, x="Jenis", y=pilihan_pie,
                         color="Jenis", text_auto='.2s',
                         title=f"Total {pilihan_pie} per Jenis")
        st.plotly_chart(fig_bar, use_container_width=True)




# --- Halaman Tabel ---
elif menu == "Tabel":
    st.subheader("Data Tabel")
    tanggal = st.date_input("Pilih Tanggal", datetime.today())
    df_filtered = df[df['Waktu'].dt.date == tanggal]
    if df_filtered.empty:
        st.warning("Tidak ada data pada tanggal tersebut.")
    else:
        st.dataframe(df_filtered)