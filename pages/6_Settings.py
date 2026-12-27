import streamlit as st

from studyplanner import storage
from studyplanner.settings import default_settings, normalize_weights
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

#literele din formula au nume mai usor de inteles in pagina
WEIGHT_NAMES = {
    "U": "Urgenta",
    "I": "Importanta",
    "D": "Dificultate",
    "L": "Lipsa de timp",
}

st.set_page_config(page_title="Setari", layout="wide")
st.title("Setari")
st.caption("Alege disponibilitatea saptamanala si cum se calculeaza prioritatea.")

try:
    priority_settings = storage.load_settings()
except (OSError, ValueError) as error:
    st.error(f"Nu am putut incarca setarile prioritatii: {error}")
    priority_settings = default_settings()
    st.warning("Poti salva setari noi sau poti reveni la valorile implicite.")

try:
    tasks = storage.load_tasks()
except (OSError, ValueError) as error:
    st.error(f"Nu am putut incarca materiile din task-uri: {error}")
    tasks = []

#afisam slidere doar pentru materiile care apar in taskuri
subjects = sorted({task.subject for task in tasks}, key=str.casefold)

#dupa salvare refacem sliderele ca sa apara valorile noi
if "priority_form_version" not in st.session_state:
    st.session_state["priority_form_version"] = 0

#pastram mesajul pentru urmatoarea incarcare a paginii
if "priority_settings_notice" in st.session_state:
    st.success(st.session_state.pop("priority_settings_notice"))

with st.container(border=True):
    st.subheader("Prioritatea task-urilor")
    st.write(
        "Ponderile sunt normalizate automat la salvare, astfel incat suma lor "
        "sa fie 1."
    )
    st.caption(
        "La materii, 1.0 inseamna pondere normala, iar valorile pot fi intre "
        "0.1 si 3.0."
    )

    if st.button("Revino la valorile implicite", key="reset_priority_settings"):
        try:
            storage.save_settings(default_settings())
        except (OSError, ValueError) as error:
            st.error(f"Nu am putut reseta setarile: {error}")
        else:
            st.session_state["priority_form_version"] += 1
            st.session_state["priority_settings_notice"] = (
                "Ponderile si multiplicatorii au revenit la valorile implicite."
            )
            st.rerun()
    st.caption("Butonul de resetare nu modifica disponibilitatea saptamanala.")

    form_version = st.session_state["priority_form_version"]
    with st.form("priority_settings_form"):
        weights = list(WEIGHT_NAMES.items())
        for index in range(0, len(weights), 2):
            columns = st.columns(2)
            for column, (weight, label) in zip(columns, weights[index:index + 2]):
                with column:
                    st.slider(
                        label,
                        min_value=0.0,
                        max_value=1.0,
                        step=0.05,
                        value=float(priority_settings["weights"][weight]),
                        format="%.2f",
                        key=f"priority_weight_{form_version}_{weight}",
                    )

        st.markdown("#### Pondere pe materie")
        if subjects:
            for index in range(0, len(subjects), 2):
                columns = st.columns(2)
                for column, subject in zip(columns, subjects[index:index + 2]):
                    with column:
                        st.slider(
                            subject,
                            min_value=0.1,
                            max_value=3.0,
                            step=0.1,
                            value=float(
                                priority_settings["subject_multipliers"].get(
                                    subject,
                                    1.0,
                                )
                            ),
                            format="%.1f",
                            key=f"subject_multiplier_{form_version}_{subject}",
                        )
        else:
            st.caption("Adauga task-uri ca sa configurezi ponderi pe materii.")

        priority_submitted = st.form_submit_button(
            "Salveaza setarile prioritatii",
            type="primary",
        )

    if priority_submitted:
        weights = {
            weight: st.session_state[f"priority_weight_{form_version}_{weight}"]
            for weight in WEIGHT_NAMES
        }
        multipliers = dict(priority_settings["subject_multipliers"])
        for subject in subjects:
            value = st.session_state[
                f"subject_multiplier_{form_version}_{subject}"
            ]
            #valoarea 1 nu schimba scorul deci nu o salvam separat
            if value == 1.0:
                multipliers.pop(subject, None)
            else:
                multipliers[subject] = value

        try:
            #ponderile se aduc la suma 1 inainte sa fie salvate
            updated_settings = {
                "weights": normalize_weights(weights),
                "subject_multipliers": multipliers,
            }
            storage.save_settings(updated_settings)
        except (OSError, ValueError) as error:
            st.error(f"Nu am putut salva setarile: {error}")
        else:
            st.session_state["priority_form_version"] += 1
            st.session_state["priority_settings_notice"] = (
                "Setarile prioritatii au fost salvate."
            )
            st.rerun()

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
