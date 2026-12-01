from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import html
import time
import uuid
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="ZapChat",
    page_icon="💬",
    layout="centered",
)

TZ_BRASILIA = ZoneInfo("America/Sao_Paulo")
UPLOAD_DIR = Path("uploads_chat")
UPLOAD_DIR.mkdir(exist_ok=True)

SALAS_DISPONIVEIS = {
    "sala de controle": "chat_sala de controle.csv",
    "TESTE": "chat_sala_TESTE.csv",
}

COLUNAS_CHAT = ["timestamp", "user", "message", "image_path"]

st.markdown(
    """
    <style>
        .stApp {
            background-color: #0b141a;
            color: #e9edef;
        }
        .block-container {
            padding-top: 3.2rem;
            padding-bottom: 3rem;
            max-width: 720px;
        }
        .wa-header {
            background-color: #111b21;
            border-left: 4px solid #00a884;
            border-radius: 10px;
            padding: 12px 16px;
            margin-bottom: 10px;
        }
        .wa-header-title {
            font-size: 1.25rem;
            font-weight: 700;
            color: #e9edef;
            margin: 0;
            line-height: 1.3;
        }
        .wa-header-sub {
            font-size: 0.82rem;
            color: #8696a0;
            margin: 2px 0 0 0;
        }
        .wa-wrap-esq {
            display: flex;
            justify-content: flex-start;
            width: 100%;
            margin: 6px 0;
        }
        .wa-wrap-dir {
            display: flex;
            justify-content: flex-end;
            width: 100%;
            margin: 6px 0;
        }
        .wa-msg-outro {
            background-color: #202c33;
            color: #e9edef;
            border-radius: 4px 12px 12px 12px;
            padding: 8px 12px;
            max-width: 78%;
            text-align: left;
        }
        .wa-msg-eu {
            background-color: #005c4b;
            color: #e9edef;
            border-radius: 12px 4px 12px 12px;
            padding: 8px 12px;
            max-width: 78%;
            text-align: left;
        }
        .wa-autor {
            font-size: 0.78rem;
            font-weight: 700;
            color: #53bdeb;
            margin-bottom: 2px;
        }
        .wa-texto {
            font-size: 0.95rem;
            line-height: 1.4;
            white-space: pre-wrap;
            word-break: break-word;
        }
        .wa-hora {
            font-size: 0.70rem;
            color: rgba(233, 237, 239, 0.72);
            text-align: right;
            margin-top: 3px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def agora_brasilia() -> datetime:
    return datetime.now(TZ_BRASILIA)


def load_chat(chat_file: str) -> pd.DataFrame:
    try:
        df = pd.read_csv(chat_file)
        for col in COLUNAS_CHAT:
            if col not in df.columns:
                df[col] = None
        return df[COLUNAS_CHAT]
    except FileNotFoundError:
        df = pd.DataFrame(columns=COLUNAS_CHAT)
        df.to_csv(chat_file, index=False)
        return df


def save_chat(df: pd.DataFrame, chat_file: str):
    df.to_csv(chat_file, index=False)


def salvar_imagem(uploaded_file, sala: str) -> str:
    ext = Path(uploaded_file.name).suffix.lower() or ".png"
    sala_dir = UPLOAD_DIR / sala
    sala_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{agora_brasilia().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}{ext}"
    full_path = sala_dir / filename
    full_path.write_bytes(uploaded_file.getbuffer())
    return str(full_path)


if "sala_atual" not in st.session_state:
    st.session_state.sala_atual = None

if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0

if "meu_nome" not in st.session_state:
    st.session_state.meu_nome = ""

# ---------------------------------------------------------
# TELA 1: LOGIN NA SALA
# ---------------------------------------------------------
if st.session_state.sala_atual is None:
    st.markdown(
        """
        <div class="wa-header">
            <p class="wa-header-title">💬 ZapChat</p>
            <p class="wa-header-sub">Digite o nome da sala para entrar</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    sala_digitada = st.text_input(
        "Nome da sala",
        type="password",
        placeholder="Digite o nome da sala...",
    ).strip()

    if st.button("Entrar", type="primary", use_container_width=True):
        if sala_digitada in SALAS_DISPONIVEIS:
            st.session_state.sala_atual = sala_digitada
            st.rerun()
        else:
            st.error("Sala inválida. Verifique o nome e tente novamente.")

# ---------------------------------------------------------
# TELA 2: DENTRO DA SALA ESCOLHIDA
# ---------------------------------------------------------
else:
    sala = st.session_state.sala_atual
    chat_file = SALAS_DISPONIVEIS[sala]
    chat_data = load_chat(chat_file)
    nome_atual = st.session_state.meu_nome.strip().lower()

    st.markdown(
        f"""
        <div class="wa-header">
            <p class="wa-header-title">Sala {html.escape(sala)}</p>
            <p class="wa-header-sub">{len(chat_data)} mensagem(ns) • Atualiza a cada 10s</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c_att, c_limpar, c_sair = st.columns(3)
    with c_att:
        if st.button("Atualizar", use_container_width=True):
            st.rerun()
    with c_limpar:
        if st.button("Limpar chat", use_container_width=True):
            chat_data = pd.DataFrame(columns=COLUNAS_CHAT)
            save_chat(chat_data, chat_file)
            st.rerun()
    with c_sair:
        if st.button("Sair da sala", use_container_width=True):
            st.session_state.sala_atual = None
            st.rerun()

    st.markdown("---")

    # Histórico de mensagens
    if chat_data.empty:
        st.caption("Nenhuma mensagem ainda nesta sala.")
    else:
        for _, row in chat_data.iterrows():
            autor = "Anônimo" if pd.isna(row["user"]) else str(row["user"]).strip()
            hora_raw = "" if pd.isna(row["timestamp"]) else str(row["timestamp"])
            hora_curta = hora_raw[11:16] if len(hora_raw) >= 16 else hora_raw
            texto = "" if pd.isna(row["message"]) else str(row["message"])
            img_path = None if pd.isna(row["image_path"]) else str(row["image_path"])

            eh_minha = bool(nome_atual) and autor.lower() == nome_atual
            wrap_cls = "wa-wrap-dir" if eh_minha else "wa-wrap-esq"
            bolha_cls = "wa-msg-eu" if eh_minha else "wa-msg-outro"
            autor_html = "" if eh_minha else f'<div class="wa-autor">{html.escape(autor)}</div>'
            texto_html = f'<div class="wa-texto">{html.escape(texto)}</div>' if texto else ""
            hora_html = f'<div class="wa-hora">{html.escape(hora_curta)}</div>'

            bolha_html = (
                f'<div class="{wrap_cls}">'
                f'<div class="{bolha_cls}">'
                f"{autor_html}"
                f"{texto_html}"
                f"{hora_html}"
                f"</div>"
                f"</div>"
            )
            st.markdown(bolha_html, unsafe_allow_html=True)

            if img_path and Path(img_path).exists():
                if eh_minha:
                    _, col_img = st.columns([0.35, 0.65])
                    with col_img:
                        st.image(img_path, use_container_width=True)
                else:
                    col_img, _ = st.columns([0.65, 0.35])
                    with col_img:
                        st.image(img_path, use_container_width=True)

    st.markdown("---")

    # Envio de mensagem e imagem
    c_nome, c_msg = st.columns([0.35, 0.65])
    with c_nome:
        username = st.text_input(
            "Seu nome",
            value=st.session_state.meu_nome,
            placeholder="Ex: User 1",
        )
        st.session_state.meu_nome = username
    with c_msg:
        message = st.text_input("Mensagem", key="message", placeholder="Digite uma mensagem...")

    # uploaded_image = st.file_uploader(
    #     "Anexar imagem",
    #     type=["png", "jpg", "jpeg", "webp", "gif"],
    #     key=f"uploader_{st.session_state.uploader_key}",
    # )
    uploaded_image = st.file_uploader(
        "Galeria / Imagem",
        type=["png", "jpg", "jpeg", "webp", "gif"],
        key=f"uploader_{st.session_state.uploader_key}",
        help="No celular, toque para escolher uma imagem da galeria.",
    )
    if st.button("Enviar", type="primary", use_container_width=True):
        tem_texto = message.strip() != ""
        tem_imagem = uploaded_image is not None

        if username.strip() == "":
            st.warning("Digite seu nome antes de enviar.")
        elif not tem_texto and not tem_imagem:
            st.warning("Digite uma mensagem ou anexe uma imagem.")
        else:
            st.session_state.meu_nome = username.strip()
            timestamp = agora_brasilia().strftime("%Y-%m-%d %H:%M:%S")
            caminho_img = salvar_imagem(uploaded_image, sala) if tem_imagem else None

            new_message = pd.DataFrame(
                [
                    {
                        "timestamp": timestamp,
                        "user": username.strip(),
                        "message": message.strip(),
                        "image_path": caminho_img,
                    }
                ]
            )
            chat_data = pd.concat([chat_data, new_message], ignore_index=True)
            save_chat(chat_data, chat_file)
            st.session_state.uploader_key += 1
            st.rerun()

    time.sleep(10)
    st.rerun()
