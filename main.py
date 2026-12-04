"""Python file to serve as the frontend"""
import streamlit as st
from streamlit_chat import message

from conversation_chain import chatbot
from app.governed_chatbot import GovernedChatbot

# Governance: every request goes through PII masking, prompt guard,
# human review and audit logging before it reaches OpenAI / Claude.
governed_chatbot = GovernedChatbot(chatbot)


# From here down is all the StreamLit UI.
st.set_page_config(page_title="Digital Support Gurus", page_icon=":robot:")
st.header("Smart Customer Support Chatbot")

if "generated" not in st.session_state:
    st.session_state["generated"] = []

if "past" not in st.session_state:
    st.session_state["past"] = []


summary = """
You can ask our Chatbot about:

- Earrings: Styles, materials, care instructions.
- Pillow: Types, sizes, recommendations.
- Phone case: Compatibility, designs, protection.
- Chair: Types (e.g., office, gaming), features, comfort.
- Shoes: Styles, sizes, brands, materials.
- Baby product: Safety, recommendations, usage instructions.
- Office products: Stationery, organization, productivity tools.
- Backpack: Sizes, features, durability, brands.
- Furniture: Types (e.g., sofas, tables), materials, assembly.
- Grocery: Products availability, prices, dietary preferences.
- Light bulb: Types (e.g., LED, incandescent), wattage, compatibility.

_If you see errors kindly refresh the page_

"""

st.markdown(summary)
st.info("ℹ️ You are talking to an AI assistant. Do not share personal data. "
        "Questions about refunds, discounts, child safety or health are passed to a human specialist.")

    

def get_text(user_input):
    input_text = st.text_input("You: ", user_input, key="input")
    return input_text


chat_history = []


question = "Hello, I need your assistance"

user_input = get_text(question)

if user_input:
    question = user_input
    result = governed_chatbot(
        {"question": user_input, "chat_history": chat_history}
    )
    chat_history.append((result["question"], result["answer"]))

    st.session_state.past.append(result["question"])
    st.session_state.generated.append(result["answer"])

    question = result["question"]

if st.session_state["generated"]:

    for i in range(len(st.session_state["generated"]) - 1, -1, -1):
        message(st.session_state["generated"][i], key=str(i))
        message(st.session_state["past"][i], is_user=True, key=str(i) + "_user")