from datetime import datetime
from zoneinfo import ZoneInfo
import time
import pandas as pd
import streamlit as st

TZ_BRASILIA = ZoneInfo("America/Sao_Paulo")

# Salas permitidas (nome_da_sala: arquivo_csv)
SALAS_DISPONIVEIS = {
    "A": "chat_sala_A.csv",
    "B": "chat_sala_B.csv",
}


def agora_brasilia() -> datetime:
    return datetime.now(TZ_BRASILIA)


def load_chat(chat_file: str) -> pd.DataFrame:
    try:
        return pd.read_csv(chat_file)
    except FileNotFoundError:
        df = pd.DataFrame(columns=["timestamp", "user", "message"])
        df.to_csv(chat_file, index=False)
        return df


def save_chat(df: pd.DataFrame, chat_file: str):
    df.to_csv(chat_file, index=False)


# Inicializa o estado da sala atual na sessão
if "sala_atual" not in st.session_state:
    st.session_state.sala_atual = None

# ---------------------------------------------------------
# TELA 1: LOGIN NA SALA (SENHA = NOME DA SALA)
# ---------------------------------------------------------
if st.session_state.sala_atual is None:
    st.title("Acesso ao Chat")

    sala_digitada = st.text_input(
        "Digite o nome da sala para entrar",
        type="password",  # Oculta o texto como senha; remova se quiser texto visível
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
        st.write("")  # Alinhamento vertical
        if st.button("Sair da sala"):
            st.session_state.sala_atual = None
            st.rerun()

    # Carrega apenas o histórico da sala atual
    chat_data = load_chat(chat_file)

    st.write("### Histórico do Chat")
    for idx, row in chat_data.iterrows():
        st.markdown(f"**{row['timestamp']} - {row['user']}:** {row['message']}")

    st.write("---")

    username = st.text_input("Seu nome", key="username")
    message = st.text_input("Sua mensagem", key="message")

    col1, col2, col3, col4, col5 = st.columns((0.3, 0.5, 0.3, 0.5, 0.26))

    with col1:
        if st.button("Enviar"):
            if username.strip() == "" or message.strip() == "":
                st.warning("Digite nome e mensagem antes de enviar.")
            else:
                timestamp = agora_brasilia().strftime("%Y-%m-%d %H:%M:%S")
                new_message = pd.DataFrame(
                    [
                        {
                            "timestamp": timestamp,
                            "user": username,
                            "message": message,
                        }
                    ]
                )
                chat_data = pd.concat(
                    [chat_data, new_message], ignore_index=True
                )
                save_chat(chat_data, chat_file)
                st.rerun()

    with col2:
        if st.button("Limpar chat"):
            chat_data = pd.DataFrame(columns=["timestamp", "user", "message"])
            save_chat(chat_data, chat_file)
            st.rerun()

    with col5:
        if st.button("Atualizar"):
            st.rerun()

    # Rerun automático apenas quando estiver dentro da sala
    time.sleep(10)
    st.rerun()
