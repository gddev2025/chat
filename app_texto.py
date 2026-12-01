from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import html
import time
import uuid
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="ZapChat - Salas",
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
        .stApp {
            background-color: #0b141a;
            color: #e9edef;
        }
        .block-container {
            padding-top: 1.2rem;
            padding-bottom: 2rem;
            max-width: 760px;
        }
        .wa-topbar {
            background-color: #202c33;
            border: 1px solid rgba(134, 150, 160, 0.16);
            border-radius: 12px 12px 0 0;
            padding: 12px 18px;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }
        .wa-title {
            font-size: 1.05rem;
            font-weight: 600;
            color: #e9edef;
            margin: 0;
        }
        .wa-subtitle {
            font-size: 0.78rem;
            color: #8696a0;
            margin: 2px 0 0 0;
        }
        .wa-chat-area {
            background-color: #0b141a;
            background-image: radial-gradient(rgba(255, 255, 255, 0.035) 1px, transparent 0);
            background-size: 22px 22px;
            border-left: 1px solid rgba(134, 150, 160, 0.16);
            border-right: 1px solid rgba(134, 150, 160, 0.16);
            padding: 16px 14px;
            min-height: 360px;
            max-height: 520px;
            overflow-y: auto;
        }
        .wa-row-outro {
            display: flex;
            justify-content: flex-start;
            margin-bottom: 10px;
        }
        .wa-row-eu {
            display: flex;
            justify-content: flex-end;
            margin-bottom: 10px;
        }
        .wa-bubble-outro {
            background-color: #202c33;
            color: #e9edef;
            border-radius: 0 10px 10px 10px;
            padding: 8px 12px 6px 12px;
            max-width: 76%;
            box-shadow: 0 1px 1px rgba(0, 0, 0, 0.25);
        }
        .wa-bubble-eu {
            background-color: #005c4b;
            color: #e9edef;
            border-radius: 10px 0 10px 10px;
            padding: 8px 12px 6px 12px;
            max-width: 76%;
            box-shadow: 0 1px 1px rgba(0, 0, 0, 0.25);
        }
        .wa-sender {
            font-size: 0.76rem;
            font-weight: 700;
            color: #53bdeb;
            margin-bottom: 2px;
        }
        .wa-text {
            font-size: 0.94rem;
            line-height: 1.4;
            word-wrap: break-word;
        }
        .wa-time {
            font-size: 0.69rem;
            color: rgba(233, 237, 239, 0.68);
            text-align: right;
            margin-top: 4px;
        }
        .wa-composer {
            background-color: #202c33;
            border: 1px solid rgba(134, 150, 160, 0.16);
            border-radius: 0 0 12px 12px;
            padding: 12px 14px;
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
        <div class="wa-topbar" style="border-radius: 12px; margin-bottom: 14px;">
            <div>
                <p class="wa-title">💬 ZapChat</p>
                <p class="wa-subtitle">Digite o nome da sala para acessar</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        sala_digitada = st.text_input(
            "Nome da sala",
            type="password",
            placeholder="Ex: A ou B",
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

    nome_atual = st.session_state.get("username", "").strip().lower()

    # Cabeçalho superior estilo barra do WhatsApp
    st.markdown(
        f"""
        <div class="wa-topbar">
            <div>
                <p class="wa-title">Sala {html.escape(sala)}</p>
                <p class="wa-subtitle">{len(chat_data)} mensagem(ns) • auto-atualiza a cada 10s</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_att, col_sair, col_limpar = st.columns(3)
    with col_att:
        if st.button("Atualizar", use_container_width=True):
            st.rerun()
    with col_limpar:
        if st.button("Limpar chat", use_container_width=True):
            chat_data = pd.DataFrame(columns=COLUNAS_CHAT)
            save_chat(chat_data, chat_file)
            st.rerun()
    with col_sair:
        if st.button("Sair da sala", use_container_width=True):
            st.session_state.sala_atual = None
            st.rerun()

    # Área de mensagens (bolhas)
    st.markdown('<div class="wa-chat-area">', unsafe_allow_html=True)

    if chat_data.empty:
        st.markdown(
            '<p class="wa-subtitle" style="text-align:center; margin-top:120px;">Nenhuma mensagem ainda nesta sala.</p>',
            unsafe_allow_html=True,
        )
    else:
        for _, row in chat_data.iterrows():
            autor = "Anônimo" if pd.isna(row["user"]) else str(row["user"]).strip()
            hora_raw = "" if pd.isna(row["timestamp"]) else str(row["timestamp"])
            hora_curta = hora_raw[11:16] if len(hora_raw) >= 16 else hora_raw
            texto = "" if pd.isna(row["message"]) else str(row["message"])
            img_path = None if pd.isna(row["image_path"]) else str(row["image_path"])

            eh_minha = bool(nome_atual) and autor.lower() == nome_atual
            row_class = "wa-row-eu" if eh_minha else "wa-row-outro"
            bubble_class = "wa-bubble-eu" if eh_minha else "wa-bubble-outro"

            sender_html = (
                "" if eh_minha else f'<div class="wa-sender">{html.escape(autor)}</div>'
            )
            msg_html = (
                f'<div class="wa-text">{html.escape(texto)}</div>' if texto else ""
            )
            time_html = f'<div class="wa-time">{html.escape(hora_curta)}</div>'

            st.markdown(
                f"""
                <div class="{row_class}">
                    <div class="{bubble_class}">
                        {sender_html}
                        {msg_html}
                        {time_html}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            if img_path and Path(img_path).exists():
                _, col_img, _ = st.columns([0.25 if eh_minha else 0.04, 0.55, 0.04 if eh_minha else 0.25])
                with col_img:
                    st.image(img_path, use_container_width=True)

    st.markdown("</div>", unsafe_allow_html=True)

    # Barra inferior de envio
    st.markdown('<div class="wa-composer">', unsafe_allow_html=True)
    c_user, c_msg = st.columns([0.32, 0.68])
    with c_user:
        username = st.text_input("Seu nome", key="username", placeholder="Seu nome")
    with c_msg:
        message = st.text_input("Mensagem", key="message", placeholder="Digite uma mensagem")

    uploaded_image = st.file_uploader(
        "Anexar imagem",
        type=["png", "jpg", "jpeg", "webp", "gif"],
        key=f"uploader_{st.session_state.uploader_key}",
    )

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

    st.markdown("</div>", unsafe_allow_html=True)

    time.sleep(10)
    st.rerun()
