import streamlit as st
import pypdf
import re
import io
import zipfile

def extract_bupot_info(pdf_bytes):
    """
    Mengekstrak Nama, NIK, dan Nomor Bukti dari teks PDF BUPOT.

    Args:
        pdf_bytes: Konten file PDF dalam bentuk bytes.

    Returns:
        Dictionary dengan 'nama', 'nik', dan 'nomor_bukti' jika berhasil,
        jika tidak, mengembalikan None.
    """
    try:
        reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
        page_text = reader.pages[0].extract_text()
        page_text = page_text.replace('\r', ' ').replace('\n', ' ')

        nomor_bukti_match = re.search(r"STATUS BUKTI PEMOTONGAN\s+([A-Z0-9]+)", page_text)
        nama_match = re.search(r"A\.2\s*Nama\s*:\s*([A-Za-z\s\.]+?)\s*A\.3", page_text)
        if not nama_match:
            nama_match = re.search(r"A\.2\s*Nama\s*:\s*([A-Za-z\s\.]+)", page_text)
        nik_match = re.search(r"A\.1\s*NIK/NPWP\s*:\s*(\d{16})", page_text)

        if nomor_bukti_match and nama_match and nik_match:
            nama = nama_match.group(1).strip()
            nik = nik_match.group(1).strip()
            nomor_bukti = nomor_bukti_match.group(1).strip()
            return {'nama': nama, 'nik': nik, 'nomor_bukti': nomor_bukti}

    except Exception as e:
        st.error(f"Terjadi kesalahan saat memproses PDF: {e}")
    
    return None


# --- Konfigurasi Halaman ---
st.set_page_config(
    page_title="BUPOT Renamer",
    page_icon="📄",
    layout="centered"
)

# --- Custom CSS untuk tampilan yang lebih rapi ---
st.markdown("""
<style>
    .main-header {
        text-align: center;
        padding: 1rem 0 0.5rem 0;
    }
    .main-header h1 {
        color: #1f77b4;
        font-size: 2.2rem;
        margin-bottom: 0.2rem;
    }
    .main-header p {
        color: #666;
        font-size: 1rem;
    }
    .stFileUploader > div {
        padding: 1rem;
    }
    .success-box {
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        border-radius: 8px;
        padding: 0.75rem 1rem;
        margin: 0.5rem 0;
    }
    .error-box {
        background-color: #f8d7da;
        border: 1px solid #f5c6cb;
        border-radius: 8px;
        padding: 0.75rem 1rem;
        margin: 0.5rem 0;
    }
    .result-container {
        background-color: #f8f9fa;
        border-radius: 10px;
        padding: 1.5rem;
        margin-top: 1rem;
    }
    .file-item {
        background-color: white;
        border-radius: 8px;
        padding: 0.75rem 1rem;
        margin: 0.5rem 0;
        border-left: 4px solid #1f77b4;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }
    .divider {
        border-top: 1px solid #e0e0e0;
        margin: 1.5rem 0;
    }
</style>
""", unsafe_allow_html=True)

# --- Header Utama ---
st.markdown("""
<div class="main-header">
    <h1>📄 BUPOT PPh 21 Renamer</h1>
    <p>Alat untuk mengganti nama file PDF BUPOT secara otomatis</p>
</div>
""", unsafe_allow_html=True)

st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

# --- Informasi Penggunaan ---
with st.expander("ℹ️ Cara Penggunaan", expanded=False):
    st.markdown("""
    **Langkah-langkah:**
    1. Unggah satu atau lebih file PDF BUPOT PPh 21
    2. Klik tombol **Proses & Ganti Nama File**
    3. Unduh file yang sudah diganti nama dalam format ZIP
    
    **Format nama file baru:** `Nama_NIK_NomorBukti.pdf`
    """)

# --- Area Upload File ---
st.subheader("📁 Unggah File PDF")
uploaded_files = st.file_uploader(
    "Pilih file PDF BUPOT yang ingin diganti namanya",
    type="pdf",
    accept_multiple_files=True,
    help="Anda dapat mengunggah beberapa file sekaligus"
)

# --- Tampilkan jumlah file yang diunggah ---
if uploaded_files:
    st.info(f"📎 **{len(uploaded_files)} file** siap diproses")
    
    # --- Tombol Proses ---
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        process_button = st.button(
            "🔄 Proses & Ganti Nama File",
            type="primary",
            use_container_width=True
        )
    
    if process_button:
        renamed_files = []
        failed_files = []
        
        # Progress bar
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        # Buat file zip di memori
        zip_buffer = io.BytesIO()
        
        with zipfile.ZipFile(zip_buffer, "a", zipfile.ZIP_DEFLATED, False) as zip_file:
            for idx, uploaded_file in enumerate(uploaded_files):
                # Update progress
                progress = (idx + 1) / len(uploaded_files)
                progress_bar.progress(progress)
                status_text.text(f"Memproses: {uploaded_file.name}")
                
                pdf_bytes = uploaded_file.getvalue()
                info = extract_bupot_info(pdf_bytes)
                
                if info:
                    sanitized_name = re.sub(r'[\\/*?:"<>|]', "", info['nama'])
                    new_filename = f"{sanitized_name}_{info['nik']}_{info['nomor_bukti']}.pdf"
                    zip_file.writestr(new_filename, pdf_bytes)
                    renamed_files.append({
                        'original': uploaded_file.name,
                        'new': new_filename,
                        'nama': info['nama'],
                        'nik': info['nik']
                    })
                else:
                    failed_files.append(uploaded_file.name)
        
        # Clear progress indicators
        progress_bar.empty()
        status_text.empty()
        
        st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
        
        # --- Hasil Pemrosesan ---
        st.subheader("📊 Hasil Pemrosesan")
        
        # Summary metrics
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total File", len(uploaded_files))
        with col2:
            st.metric("Berhasil", len(renamed_files), delta=None)
        with col3:
            st.metric("Gagal", len(failed_files), delta=None if len(failed_files) == 0 else f"-{len(failed_files)}")
        
        # File yang berhasil
        if renamed_files:
            st.markdown("#### ✅ File Berhasil Diproses")
            for item in renamed_files:
                with st.container():
                    st.markdown(f"""
                    <div class="file-item">
                        <strong>📄 {item['new']}</strong><br>
                        <small style="color: #666;">Dari: {item['original']}</small>
                    </div>
                    """, unsafe_allow_html=True)
            
            # Tombol Download
            st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
            zip_buffer.seek(0)
            
            col1, col2, col3 = st.columns([1, 2, 1])
            with col2:
                st.download_button(
                    label="⬇️ Unduh Semua File (.zip)",
                    data=zip_buffer,
                    file_name="bupot_renamed.zip",
                    mime="application/zip",
                    use_container_width=True
                )
        
        # File yang gagal
        if failed_files:
            st.markdown("#### ❌ File Gagal Diproses")
            st.warning("File berikut tidak dapat diproses (kemungkinan format berbeda):")
            for f in failed_files:
                st.markdown(f"- `{f}`")

# --- Footer ---
st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
st.markdown("""
<div style="text-align: center; color: #888; font-size: 0.85rem;">
    <p>💡 Pastikan file PDF adalah dokumen BUPOT PPh 21 yang valid</p>
</div>
""", unsafe_allow_html=True)
