from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import time
import uuid
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Chat por Salas",
    page_icon="💬",
    layout="centered",
)

TZ_BRASILIA = ZoneInfo("America/Sao_Paulo")
UPLOAD_DIR = Path("uploads_chat")
UPLOAD_DIR.mkdir(exist_ok=True)

# Salas permitidas (nome_da_sala: arquivo_csv)
SALAS_DISPONIVEIS = {
    "A": "chat_sala_A.csv",
    "B": "chat_sala_B.csv",
}

COLUNAS_CHAT = ["timestamp", "user", "message", "image_path"]

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.8rem;
            padding-bottom: 2.5rem;
            max-width: 780px;
        }
        .chat-header-card {
            background: linear-gradient(135deg, rgba(30, 104, 246, 0.16), rgba(43, 123, 120, 0.16));
            border: 1px solid rgba(148, 163, 184, 0.22);
            border-radius: 14px;
            padding: 16px 20px;
            margin-bottom: 14px;
            backdrop-filter: blur(8px);
        }
        .chat-meta {
            font-size: 0.78rem;
            opacity: 0.72;
            margin-bottom: 4px;
        }
        .msg-text {
            font-size: 0.98rem;
            line-height: 1.45;
            margin-bottom: 6px;
        }
        div[data-testid="stFileUploader"] section {
            border-radius: 10px;
            padding: 10px 14px;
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

# ---------------------------------------------------------
# TELA 1: LOGIN NA SALA
# ---------------------------------------------------------
if st.session_state.sala_atual is None:
    st.markdown(
        """
        <div class="chat-header-card">
            <h2 style="margin:0 0 4px 0;">💬 Acesso ao Chat</h2>
            <p style="margin:0; opacity:0.8;">Informe o nome da sala para entrar na conversa.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        sala_digitada = st.text_input(
            "Nome da sala",
            type="password",
            placeholder="Digite o nome da sala...",
        ).strip()

        if st.button("Entrar na sala", type="primary", use_container_width=True):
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

    col_info, col_acoes = st.columns([0.72, 0.28])
    with col_info:
        st.markdown(
            f"""
            <div class="chat-header-card">
                <h2 style="margin:0;">Sala {sala}</h2>
                <span style="font-size:0.85rem; opacity:0.8;">{len(chat_data)} mensagem(ns) • Atualização automática a cada 10s</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_acoes:
        st.write("")
        if st.button("Atualizar agora", use_container_width=True):
            st.rerun()
        if st.button("Sair da sala", use_container_width=True):
            st.session_state.sala_atual = None
            st.rerun()

    # Área do histórico com st.chat_message
    with st.container(border=True):
        st.subheader("Histórico")
        if chat_data.empty:
            st.info("Nenhuma mensagem ainda nesta sala. Seja o primeiro a enviar!")
        else:
            for _, row in chat_data.iterrows():
                autor = "Anônimo" if pd.isna(row["user"]) else str(row["user"])
                hora = "" if pd.isna(row["timestamp"]) else str(row["timestamp"])
                texto = "" if pd.isna(row["message"]) else str(row["message"])
                img_path = None if pd.isna(row["image_path"]) else str(row["image_path"])

                with st.chat_message("user"):
                    st.markdown(
                        f'<div class="chat-meta"><strong>{autor}</strong> • {hora}</div>',
                        unsafe_allow_html=True,
                    )
                    if texto:
                        st.markdown(f'<div class="msg-text">{texto}</div>', unsafe_allow_html=True)
                    if img_path and Path(img_path).exists():
                        st.image(img_path, width=340)

    # Caixa de envio estilizada
    with st.container(border=True):
        st.subheader("Nova mensagem")
        col_nome, col_msg = st.columns([0.35, 0.65])
        with col_nome:
            username = st.text_input("Seu nome", key="username", placeholder="Ex: Rafael")
        with col_msg:
            message = st.text_input("Mensagem", key="message", placeholder="Escreva algo...")

        uploaded_image = st.file_uploader(
            "Anexar imagem",
            type=["png", "jpg", "jpeg", "webp", "gif"],
            key=f"uploader_{st.session_state.uploader_key}",
        )

        b_enviar, b_limpar, _ = st.columns([0.28, 0.28, 0.44])

        with b_enviar:
            if st.button("Enviar", type="primary", use_container_width=True):
                tem_texto = message.strip() != ""
                tem_imagem = uploaded_image is not None

                if username.strip() == "":
                    st.warning("Digite seu nome antes de enviar.")
                elif not tem_texto and not tem_imagem:
                    st.warning("Digite uma mensagem ou anexe uma imagem.")
                else:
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

        with b_limpar:
            if st.button("Limpar chat", use_container_width=True):
                chat_data = pd.DataFrame(columns=COLUNAS_CHAT)
                save_chat(chat_data, chat_file)
                st.rerun()

    time.sleep(10)
    st.rerun()
