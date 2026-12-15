from db import database
from file_repository import export_tasks
from task_service import TaskService

EXPORT_FILE = "tasks_export.json"


def print_tasks(tasks):
    if len(tasks) == 0:
        print("No tasks have been added yet!")
    else:
        for task in tasks:
            print("ID:", task["id"])
            print("Title:", task["title"])
            if task["completed"]:
                print("Status: Completed")
            else:
                print("Status: Incomplete")


def main():
    database.init_db()
    service = TaskService()

    while True:
        print("\n")
        print("==============================")
        print("         TASK MANAGER         ")
        print("==============================")
        print("\n")
        print("1. Add task")
        print("2. Delete task(s)")
        print("3. List Tasks")
        print("4. Complete Task")
        print("5. Export tasks to JSON")
        print("6. Import tasks from JSON")
        print("7. Exit \n")

        menu_input = input("Select an option: ").strip()

        match menu_input:
            case "1":
                task_title = input("Input task title: ")
                print(service.add_task(task_title)[1])

            case "2":
                option = input("Delete all tasks? (y/n): ")
                if option == "n":
                    task_id = input("Input task id for deletion: ")
                    try:
                        task_id = int(task_id)
                        print(service.delete_task(task_id)[1])
                    except ValueError:
                        print("Invalid id")
                elif option == "y":
                    print(service.delete_task(delete_all=True)[1])
                else:
                    print("Invalid Response!")

            case "3":
                print_tasks(service.list_tasks())

            case "4":
                task_id = input("Enter task id: ")
                try:
                    task_id = int(task_id)
                    print(service.complete_task(task_id)[1])
                except ValueError:
                    print("Invalid id")

            case "5":
                print(export_tasks(service.list_tasks(), EXPORT_FILE))

            case "6":
                filename = input("JSON file to import: ")
                print(service.import_tasks(filename)[1])

            case "7":
                print("Goodbye!")
                break

            case _:
                print("Invalid input")


if __name__ == "__main__":
    main()
