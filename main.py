from storage import load_tasks, save_tasks


def ask_number(tasks):
    try:
        number = int(input("Task Number: "))
    except ValueError:
        print("Enter a Valid Number!")
        return None

    if 1 <= number <= len(tasks):
        return number - 1

    print("Task not Found")
    return None


tasks = load_tasks()

while True:
    command = input("> ").strip().lower()

    if command == "add":
        title = input("Task: ").strip()
        if title:
            tasks.append({"title": title, "done": False})
            save_tasks(tasks)
            print("Task Added")
    elif command == "list":
        for number, task in enumerate(tasks, start=1):
            mark = "x" if task["done"] else " "
            print(f"{number}. [{mark}] {task['title']}")
    elif command == "done":
        index = ask_number(tasks)
        if index is not None:
            tasks[index]["done"] = True
            save_tasks(tasks)
    elif command == "delete":
        index = ask_number(tasks)
        if index is not None:
            tasks.pop(index)
            save_tasks(tasks)
    elif command == "exit":
        break
    else:
        print("Valid Commands: add, list, done, delete, exit")