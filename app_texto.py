from datetime import datetime
from zoneinfo import ZoneInfo
import time
import pandas as pd
import streamlit as st

CHAT_FILE = "chat.csv"
TZ_BRASILIA = ZoneInfo("America/Sao_Paulo")


def agora_brasilia() -> datetime:
    return datetime.now(TZ_BRASILIA)


# Função para carregar mensagens
def load_chat():
    try:
        return pd.read_csv(CHAT_FILE)
    except FileNotFoundError:
        df = pd.DataFrame(columns=["timestamp", "user", "message"])
        df.to_csv(CHAT_FILE, index=False)
        return df


# Função para salvar mensagens
def save_chat(df):
    df.to_csv(CHAT_FILE, index=False)


st.title("Chat")

# Carrega chat
chat_data = load_chat()

# Mostra histórico do chat
st.write("### Histórico do Chat")
for idx, row in chat_data.iterrows():
    st.markdown(f"**{row['timestamp']} - {row['user']}:** {row['message']}")

st.write("---")

# Input usuário e mensagem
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
            chat_data = pd.concat([chat_data, new_message], ignore_index=True)
            save_chat(chat_data)
            st.rerun()

with col2:
    if st.button("Limpar chat"):
        aux_timestamp = agora_brasilia().strftime("%Y_%m_%d__%H_%M_%S")
        chat_data = pd.DataFrame(columns=["timestamp", "user", "message"])
        save_chat(chat_data)
        st.rerun()

with col5:
    if st.button("Atualizar"):
        st.rerun()

# Rerun automático a cada 10 segundos
time.sleep(10)
st.rerun()
