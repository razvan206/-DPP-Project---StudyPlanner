from studyplanner import ui
from studyplanner.storage import load_tasks, save_tasks

#paastram valorile task-urilor si ale bifelor pentru comparatie
def get_task_data(tasks):
    data = []
    for task in tasks:
        data.append(task.model_dump())
    return data

def main():
    try:
        tasks = load_tasks()
    except (OSError, ValueError) as error:
        print("nu am putut incarca task-urile din data/tasks.json")
        ui.show_error(error)
        return

    saved_data = get_task_data(tasks)
    while True:
        option = ui.show_menu()

        if option == 0:
            if get_task_data(tasks) == saved_data:
                break
            if ui.confirm("iesi fara sa salvezi modificarile?"):
                break
        elif option == 1:
            ui.show_tasks(tasks)
        elif option == 2:
            ui.create_task(tasks)
        elif option == 8:
            ui.show_study_plan(tasks)
        elif option == 9:
            ui.get_availability(edit=True)
        else:
            #pentru optiunile 3-7 alegem mai intaai un task
            task = ui.choose_task(tasks)
            if task is None:
                continue
            if option == 3:
                ui.edit_task(tasks, task)
            elif option == 4:
                ui.delete_task(tasks, task)
            elif option == 5:
                ui.change_status(tasks, task)
            elif option == 6:
                ui.edit_checklist(tasks, task)
            elif option == 7:
                ui.show_task_details(task)

        #salvam doar daca s-a schimbat ceva
        current_data = get_task_data(tasks)
        if current_data != saved_data:
            try:
                save_tasks(tasks)
                saved_data = current_data
            except OSError as error:
                print("modificarile nu au fost salvate pe disc")
                ui.show_error(error)

if __name__ == "__main__":
    main()
