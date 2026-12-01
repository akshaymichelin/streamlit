import streamlit as st

st.title("My First Streamlit App")
st.write("Hello! This app is running.")

name = st.text_input("What's your name?")

if st.button("Greet me"):
    if name.strip():
        st.success(f"Hello, {name}!")
if st.button("Celebrate"):
    st.balloons()
    else:
        st.info("Enter your name first.")
