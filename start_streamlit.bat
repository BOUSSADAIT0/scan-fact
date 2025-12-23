@echo off
echo ====================================
echo   Interface Streamlit - Scanner Docs
echo ====================================
echo.
cd server
echo Demarrage de l'interface Streamlit...
echo L'interface sera accessible sur http://localhost:8501
echo.
streamlit run streamlit_app.py
pause

