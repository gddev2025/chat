from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import time
import uuid
import pandas as pd
import streamlit as st

TZ_BRASILIA = ZoneInfo("America/Sao_Paulo")
UPLOAD_DIR = Path("uploads_chat")
UPLOAD_DIR.mkdir(exist_ok=True)

# Salas permitidas (nome_da_sala: arquivo_csv)
SALAS_DISPONIVEIS = {
    "A": "chat_sala_A.csv",
    "B": "chat_sala_B.csv",
}

COLUNAS_CHAT = ["timestamp", "user", "message", "image_path"]


def agora_brasilia() -> datetime:
    return datetime.now(TZ_BRASILIA)


def load_chat(chat_file: str) -> pd.DataFrame:
    try:
        df = pd.read_csv(chat_file)
        # Garante compatibilidade caso o CSV antigo não tenha image_path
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


# Inicializa estados da sessão
if "sala_atual" not in st.session_state:
    st.session_state.sala_atual = None

if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0

# ---------------------------------------------------------
# TELA 1: LOGIN NA SALA (SENHA = NOME DA SALA)
# ---------------------------------------------------------
if st.session_state.sala_atual is None:
    st.title("Acesso ao Chat")

    sala_digitada = st.text_input(
        "Digite o nome da sala para entrar",
        type="password",
    ).strip()

    if st.button("Entrar"):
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

    col_titulo, col_sair = st.columns([0.8, 0.2])
    with col_titulo:
        st.title(f"Chat - Sala {sala}")
    with col_sair:
        st.write("")
        if st.button("Sair da sala"):
            st.session_state.sala_atual = None
            st.rerun()

    chat_data = load_chat(chat_file)

    st.write("### Histórico do Chat")
    for idx, row in chat_data.iterrows():
        texto = "" if pd.isna(row["message"]) else str(row["message"])
        st.markdown(f"**{row['timestamp']} - {row['user']}:** {texto}")

        img_path = None if pd.isna(row["image_path"]) else str(row["image_path"])
        if img_path and Path(img_path).exists():
            st.image(img_path, width=320)

    st.write("---")

    username = st.text_input("Seu nome", key="username")
    message = st.text_input("Sua mensagem", key="message")
    uploaded_image = st.file_uploader(
        "Anexar imagem",
        type=["png", "jpg", "jpeg", "webp", "gif"],
        key=f"uploader_{st.session_state.uploader_key}",
    )

    col1, col2, col3, col4, col5 = st.columns((0.3, 0.5, 0.3, 0.5, 0.26))

    with col1:
        if st.button("Enviar"):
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

                # Reseta o uploader para não reenviar a mesma imagem
                st.session_state.uploader_key += 1
                st.rerun()

    with col2:
        if st.button("Limpar chat"):
            chat_data = pd.DataFrame(columns=COLUNAS_CHAT)
            save_chat(chat_data, chat_file)
            st.rerun()

    with col5:
        if st.button("Atualizar"):
            st.rerun()

    # Rerun automático apenas quando estiver dentro da sala
    time.sleep(10)
    st.rerun()
