# StudyPlanner

StudyPlanner este o aplicație pentru studenți care ține evidența temelor, proiectelor și examenelor, calculează prioritatea fiecăruia și generează un plan de studiu pentru următoarele 7 zile, în funcție de timpul disponibil.

Aplicația are o interfață web, realizată cu Streamlit, și una pentru consolă. Ambele folosesc aceleași date, salvate local în format JSON.

## Funcționalități

- **Gestionarea task-urilor**: adăugare, editare, ștergere și marcare ca terminat, cu câmpuri specifice pentru teme, proiecte și examene.
- **Checklist**: cerințe, funcționalități sau capitole care pot fi bifate, cu afișarea progresului.
- **Prioritate automată**: un scor de la 0 la 100, care poate fi înlocuit cu un nivel ales manual.
- **Filtrare și sortare**: după stare, materie și tip, respectiv după deadline sau prioritate.
- **Plan săptămânal**: împarte timpul disponibil în sesiuni de 30 de minute, afișează un grafic pe materii și poate fi descărcat ca fișier text.
- **Dashboard**: statistici generale, termene apropiate sau depășite, progres pe materii și activitatea din săptămâna curentă.
- **Disponibilitate** — selectarea intervalelor libere în calendarul săptămânal.
- **Setări** — ponderile priorității și importanța fiecărei materii.

## Tehnologii

| Tehnologie | Rol |
|---|---|
| Python 3.11+ | limbajul aplicației |
| Pydantic | definirea și validarea datelor |
| Streamlit | interfața web |
| Pandas și Altair | graficul planului săptămânal |
| pytest | teste automate |

## Instalare

1. Clonează proiectul:

   ```bash
   git clone https://github.com/razvan206/-DPP-Project---StudyPlanner.git studyplanner-app
   cd studyplanner-app
   ```

2. Creează și activează un mediu virtual:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

   Pe Windows, activarea se face cu `.venv\Scripts\activate`.

3. Instalează dependențele:

   ```bash
   python3 -m pip install -r requirements.txt
   ```

## Utilizare

La deschiderea unui terminal nou, reactiveaza mediul virtual din folderul proiectului cu `source .venv/bin/activate` pe macOS sau Linux ori cu `.venv\Scripts\activate` pe Windows.

**Interfața web**

```bash
python3 -m streamlit run app.py
```

Aplicația se deschide în browser, la adresa `http://localhost:8501`.

**Interfața pentru consolă**

```bash
python3 main.py
```

Pentru un prim plan de studiu:

1. selectează intervalele libere în pagina **Disponibilitate**;
2. adaugă task-uri și completează câmpul **Minute ramase**, cu cel puțin 30 de minute;
3. apasă **Genereaza planul saptamanal** în pagina **Plan de studiu**.

## Cum se calculează prioritatea

Scorul combină patru factori, fiecare cu valori între 0 și 1:

| Factor | Pondere implicită | Descriere |
|---|---|---|
| Urgență | 35% | crește în ultimele 14 zile înainte de deadline |
| Importanță | 25% | punctele task-ului, raportate la 10 |
| Dificultate | 15% | dificultatea, raportată la 5 |
| Lipsa de timp | 25% | partea din muncă ce nu încape în timpul disponibil până la deadline |

Rezultatul se înmulțește cu ponderea materiei, apoi se adaugă un bonus pentru proiecte (3 puncte) sau examene (5 puncte).

| Scor | Nivel |
|---|---|
| 80–100 | Critică |
| 60–79 | Mare |
| 35–59 | Medie |
| sub 35 | Mică |

## Teste

```bash
python3 -m pytest
```

Testele acoperă modelele de date, validarea, operațiile cu task-uri, salvarea, calculul priorității, generarea planului, meniul din consolă și paginile **Plan de studiu** și **Setari**.

## Structura proiectului

```text
├── app.py                  # aplicația web: meniul și dashboard-ul
├── main.py                 # aplicația pentru consolă
├── pages/
│   ├── 1_Tasks.py          # lista de task-uri
│   ├── 2_Add_Edit.py       # formularul de adăugare și editare
│   ├── 3_Study_Plan.py     # planul săptămânal
│   ├── 4_Settings.py       # setările
│   └── 5_Availability.py   # calendarul de disponibilitate
├── studyplanner/
│   ├── models.py           # modelele de date și constantele
│   ├── validation.py       # verificarea datelor introduse
│   ├── tasks.py            # operațiile cu task-uri și checklist
│   ├── storage.py          # citirea și salvarea fișierelor JSON
│   ├── priority.py         # calculul priorității
│   ├── planner.py          # generarea planului
│   ├── settings.py         # valorile implicite și ponderile
│   ├── ui.py               # interfața pentru consolă
│   └── web_state.py        # starea aplicației web
├── tests/                  # testele automate
├── data/                   # datele utilizatorului, generate local
└── docs/                   # documentația proiectului
```

Datele se salvează în `data/tasks.json`, `data/availability.json`, `data/availability_intervals.json` și `data/settings.json`. Aceste fișiere nu sunt incluse în Git.

## Echipa

| Membru | Contribuție principală |
|---|---|
| Răzvan | modelele de date, validarea, operațiile cu task-uri, lista și formularul de task-uri |
| Alessia | salvarea datelor, interfața pentru consolă, dashboard-ul și calendarul de disponibilitate |
| Ana | calculul priorității, generarea planului, paginile de plan și setări |
