name = input("Your Name: ")
print(f"Hi {name}. Assistant is Ready.")

tasks = []

while True:
    command = input("> ").strip().lower()

    if command == "add":
        task = input("Task: ").strip()
        if task:
            tasks.append(task)
            print("Task Added")
    elif command == "list":
        for number, task in enumerate(tasks, start=1):
            print(f"{number}. {task}")
    elif command == "exit":
        break
    else:
        print("Commands: add, list, exit")