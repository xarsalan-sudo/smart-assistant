const $ = (id) => document.getElementById(id);
const list = document.querySelector("ul");
const reminded = new Set();

function confirmDelete(title) {
  const dialog = $("confirm");
  $("confirm-text").textContent =
    `Are you sure you want to permanently delete "${title}"? This action cannot be undone.`;
  dialog.returnValue = "";
  dialog.showModal();

  return new Promise((resolve) => {
    dialog.onclose = () => resolve(dialog.returnValue === "delete");
  });
}

async function removeTask(id, title) {
  if (!(await confirmDelete(title))) return;
  await pywebview.api.delete_task(id);
  $("message").textContent = `Deleted: ${title}`;
  render();
}

async function render() {
  const tasks = await pywebview.api.get_tasks();
  list.replaceChildren();

  for (const [id, title, done, due] of tasks) {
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

    const when = document.createElement("span");
    when.className = "due";
    when.textContent = due || "";

    const remove = document.createElement("button");
    remove.textContent = "Delete";
    remove.className = "delete";
    remove.onclick = () => removeTask(id, title);

    item.append(box, text, when, remove);
    list.append(item);
  }
}

async function runCommand() {
  const text = $("command").value.trim();
  if (!text || $("run").disabled) return;

  $("run").disabled = true;
  $("message").textContent = "Thinking...";

  const result = await pywebview.api.command(text);
  $("message").textContent = result.message;
  if (!result.keep) $("command").value = "";
  $("run").disabled = false;

  if (result.confirm_id) await removeTask(result.confirm_id, result.title);
  render();
}

async function checkReminders() {
  const tasks = await pywebview.api.get_tasks();

  for (const [id, title, done, due] of tasks) {
    if (done || !due || due.length < 16 || reminded.has(id)) continue;

    const late = Date.now() - new Date(due.replace(" ", "T"));
    if (late >= 0 && late < 5 * 60 * 1000) {
      reminded.add(id);
      $("reminder").textContent = `Reminder: ${title} (${due.slice(11)})`;
      $("reminder").hidden = false;
    }
  }
}

$("run").onclick = runCommand;
$("command").onkeydown = (event) => { if (event.key === "Enter") runCommand(); };
$("reminder").onclick = () => { $("reminder").hidden = true; };

window.addEventListener("pywebviewready", () => {
  render();
  setInterval(checkReminders, 15000);
});