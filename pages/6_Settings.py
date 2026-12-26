import streamlit as st

from studyplanner import storage
from studyplanner.web_state import get_availability


#aici sunt numele zilelor care apar in pagina
DAY_NAMES = {
    "mon": "Luni",
    "tue": "Marti",
    "wed": "Miercuri",
    "thu": "Joi",
    "fri": "Vineri",
    "sat": "Sambata",
    "sun": "Duminica",
}

st.set_page_config(page_title="Setari", layout="wide")
st.title("Setari")
st.caption("Alege cat timp ai disponibil pentru studiu in fiecare zi.")

#citim programul salvat sau valorile implicite daca nu a fost salvat unul
availability = get_availability()

with st.container(border=True):
    st.subheader("Disponibilitate saptamanala")
    st.write(
        "Timpul este introdus in minute. Planul imparte disponibilitatea in "
        "sesiuni de 30 de minute."
    )

    with st.form("availability_settings"):
        days = list(DAY_NAMES.items())
        #punem zilele cate doua ca sa fie mai usor de citit
        for index in range(0, len(days), 2):
            columns = st.columns(2)
            for column, (day, label) in zip(columns, days[index:index + 2]):
                with column:
                    st.number_input(
                        label,
                        min_value=0,
                        max_value=storage.MINUTES_PER_DAY,
                        step=30,
                        value=availability[day],
                        key=f"availability_{day}",
                        help="Poti introduce de la 0 la 1440 de minute.",
                    )

        submitted = st.form_submit_button(
            "Salveaza disponibilitatea",
            type="primary",
        )

    if submitted:
        #luam valorile din formular si le salvam in fisier
        updated_availability = {
            day: st.session_state[f"availability_{day}"]
            for day in DAY_NAMES
        }
        try:
            storage.save_availability(updated_availability)
        except (OSError, ValueError) as error:
            st.error(f"Nu am putut salva disponibilitatea: {error}")
        else:
            st.success("Disponibilitatea a fost salvata.")

st.info("Planul saptamanal foloseste disponibilitatea salvata aici.")
