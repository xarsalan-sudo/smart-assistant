const $ = (id) => document.getElementById(id);
const list = document.querySelector("ul");
let lastText = "";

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
    remove.onclick = async () => {
      await pywebview.api.delete_task(id);
      render();
    };

    item.append(box, text, when, remove);
    list.append(item);
  }
}

async function addTask() {
  const result = await pywebview.api.add_task($("title").value);
  $("message").textContent = result.message;
  if (!result.keep) $("title").value = "";
  render();
}

async function runCommand() {
  const text = $("command").value.trim();
  if (!text || $("run").disabled) return;

  lastText = text;
  $("run").disabled = true;
  $("teach").hidden = true;
  $("message").textContent = "Thinking...";

  const result = await pywebview.api.command(text);
  $("message").textContent = result.message;

  if (result.confirm_id && confirm(`Delete "${result.title}"?`)) {
    await pywebview.api.delete_task(result.confirm_id);
    $("message").textContent = `Deleted: ${result.title}`;
  }

  if (!result.keep) $("command").value = "";
  $("run").disabled = false;
  $("teach-open").hidden = false;
  render();
}

async function saveRule() {
  const saved = await pywebview.api.teach(lastText, $("teach-action").value, $("teach-task").value);
  $("message").textContent = saved
    ? "Learned. Run the sentence again."
    : "Task name must be part of the sentence, with a command word.";

  if (saved) {
    $("command").value = lastText;
    $("teach-task").value = "";
    $("teach").hidden = true;
  }
}

$("add").onclick = addTask;
$("title").onkeydown = (event) => { if (event.key === "Enter") addTask(); };
$("run").onclick = runCommand;
$("command").onkeydown = (event) => { if (event.key === "Enter") runCommand(); };
$("teach-open").onclick = () => { $("teach").hidden = false; };
$("teach-save").onclick = saveRule;

window.addEventListener("pywebviewready", render);