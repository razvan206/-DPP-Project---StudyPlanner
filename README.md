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

## Probleme intampinate si rezolvarea lor

### Razvan
In trecut am mai lucrat cu python dar nu am facut niste proiecte complexe, cu ocazia acestui proiect m-am familiarizat cu sintaxa generala python si cateva biblioteci pe care le-am folosit in realizare acestui proiect : pydantic pentru prelucrare de date si streamlit pentru partea de frontend.

**Modelul de date (`models.py`)**
In acest fisier am definit principalele modele de date cu care lucreaza aplicatia noastra : Task-uri si CheckList-uri cu ajutorul clasei Basemodel, de asemenea am definit si cateva constante care sa fie de folos in alte fisiere, cea mai mare provocare a fost in stabilirea campurilor pentru fiecare tip, ex : homework, project sau exam, peste acestea specifice tipurilor am avut si o parte comuna pentru fiecare "Task" - general.

**Adaugarea si modificarea task-urilor (`tasks.py`)**
Task.py contine in mare parte logica aplicatiei prin care se pot face diverse operatii cu task-uri, adaugare, stergere, updatare precum si sortarea lor.

**Detaliile diferite pentru fiecare tip (`2_Add_Edit.py`)**
In aceasta pagina de frontend am facut prelucrarea vizuala a task-urilor pe langa cea din consola facuta de colegele mele unde fiecare detaliu al unui task poate fi editat si salvat ulterior, aici dificultatea a fost in stabilirea unui mod de a salva acel "session state" si a pastra modificarile consecvente intre rulari, am avut ceva de depanat si de rezolvat bug-uri dar intr-un final am facut totul sa mearga cum trebuie.

**Filtrele si sortarea (`1_Tasks.py`)**
Aici am facut o interfata intuitiva, simpla cu lista task-urilor din stocarea locala cu cateva butoane de sters,adaugat,editat si bifat lucruri din checklist, asta mi-a placut cum a iesit deoarece task-urile erau usor de vizualizat si de asemenea am pus posibilitatea de a sorta dupa toate criteriile : deadline, prioritate precum si altele.

### Alessia
Am invatat Python lucrand la proiectul acesta, asta a fost priima provocare, dupa:

**Calendarul (`5_Availability.py`)**
Stiam cum voiam sa arate calendarul, dar nu stiam cum sa fac selectia cu mouse-ul in Streamlit. Am facut tabelull cu HTML si CSS, iar cu JavaScript am trimis catre Python orele selectate. In Python am pastrat si partile ramase dupa stergere. De exemplu, daca sterg ora 11-12 din intervalul 10-13, raman marcate 10-11 si 12-13.

**Modificarile din consola (`main.py`)**
Voiam s sa salvez task urile doar cand se schimba ceva. Ca in Javaa, prin `saved_tasks = tasks` as fi avut doua referinte la aceeasi lista. Am folosit `deepcopy` ca sa pastrez o copie separata si sa pot observa chiar si schimbarea unei singure bife.

**Progresul (`ui.py` si `app.py`)**
Uneele cerinte dureaza mai mult decat altele. Am folosit aceeasi functie inn consola si pe dashboard ca sa calculez progresul dupa minutele estimate. Daca lipseste vreo estimare, ma iau dupa numarul de bife.

**Activitatea saptamanala (`web_state.py`)**
Dintr o bifa nu puteam afla cand am terminat cerinta. Am calculat dataa de luni a saptamanii curente si am folosit `done_date` ca sa afisez doar ce am bifat de atunci pana azi.

**Salvarea datelor (`storage.py` si `test_storage.py`)**
Nu voiam sa pierd task urile daca salvarea esua. Am scris datele mai intai intr-un fisier temporar si am inlocuitt originalul doar dupa ce scrierea a reusit. In `pytest` am simulat lipsa spatiului pe disc si am verificat ca pot incarca in continuare datele vechi.
