from database import create_table, add_task, get_tasks, complete_task, delete_task


def ask_task_id():
    tasks = get_tasks()

    try:
        number = int(input("Task Number: "))
    except ValueError:
        print("Enter a Valid Number!")
        return None

    if 1 <= number <= len(tasks):
        return tasks[number - 1][0]

    print("Task not Found")
    return None


create_table()

while True:
    command = input("> ").strip().lower()

    if command == "add":
        title = input("Task: ").strip()
        if title:
            add_task(title)
            print("Task Added")
    elif command == "list":
        for number, (task_id, title, done, due) in enumerate(get_tasks(), start=1):
            mark = "x" if done else " "
            print(f"{number}. [{mark}] {title} {due or ''}")
    elif command == "done":
        task_id = ask_task_id()
        if task_id is not None:
            complete_task(task_id)
    elif command == "delete":
        task_id = ask_task_id()
        if task_id is not None:
            delete_task(task_id)
    elif command == "exit":
        break
    else:
        print("Valid Commands: add, list, done, delete, exit")