const input = document.getElementById("title");
const list = document.querySelector("ul");

async function render() {
  const tasks = await pywebview.api.get_tasks();
  list.replaceChildren();

  for (const [id, title, done] of tasks) {
    const item = document.createElement("li");

    const box = document.createElement("input");
    box.type = "checkbox";
    box.checked = Boolean(done);
    box.onchange = async () => {
      await pywebview.api.set_done(id, box.checked);
      render();
    };

    const text = document.createElement("span");
    text.textContent = title;

    const remove = document.createElement("button");
    remove.textContent = "Delete";
    remove.onclick = async () => {
      await pywebview.api.delete_task(id);
      render();
    };

    item.append(box, text, remove);
    list.append(item);
  }
}

async function addTask() {
  await pywebview.api.add_task(input.value);
  input.value = "";
  render();
}

document.getElementById("add").onclick = addTask;
input.onkeydown = (event) => {
  if (event.key === "Enter") addTask();
};

window.addEventListener("pywebviewready", render);