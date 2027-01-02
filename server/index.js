const MODEL = "gemini-3.5-flash-lite";

const SCHEMA = {
  type: "object",
  properties: {
    action: { type: "string", enum: ["add", "update", "delete", "delete_all", "unknown"] },
    items: {
      type: "array",
      items: {
        type: "object",
        properties: { title: { type: "string" }, due: { type: "string" } },
        required: ["title", "due"],
      },
    },
    ids: { type: "array", items: { type: "integer" } },
    changes: {
      type: "array",
      items: {
        type: "object",
        properties: {
          id: { type: "integer" },
          title: { type: "string" },
          due: { type: "string" },
          done: { type: "boolean" },
        },
        required: ["id", "title", "due", "done"],
      },
    },
    reply: { type: "string" },
    options: { type: "array", items: { type: "string" } },
  },
  required: ["action", "items", "ids", "changes", "reply", "options"],
};

const fail = (status, error) => Response.json({ error }, { status });

export default {
  async fetch(request, env) {
    if (request.method !== "POST") return fail(405, "POST only");

    const ip = request.headers.get("CF-Connecting-IP") ?? "unknown";
    const user = await env.PER_USER.limit({ key: ip });
    const all = user.success && (await env.EVERYONE.limit({ key: "all" }));
    if (!user.success || !all.success) return fail(429, "Too many requests");

    const raw = await request.text();
    if (raw.length > 20000) return fail(413, "Request too large");

    let data;
    try {
      data = JSON.parse(raw);
    } catch {
      return fail(400, "Invalid JSON");
    }

    const { text, now, tasks, rules, memory } = data ?? {};
    if (typeof text !== "string" || !text.trim() || text.length > 500 || !Array.isArray(tasks)) {
      return fail(400, "Invalid input");
    }

    const language = data.language === "Urdu" ? "Urdu (Urdu script)" : "English";

    const prompt = `You control a to-do app. The user writes casually, in any language or script.
Now: ${String(now).slice(0, 40)}
Tasks: ${JSON.stringify(tasks.slice(0, 100))}
Phrases the user taught, as (template, action): ${JSON.stringify(rules ?? []).slice(0, 2000)}

Earlier answers from this user: ${JSON.stringify(Array.isArray(memory) ? memory.slice(0, 20) : []).slice(0, 3000)}
Use them to resolve the same kind of doubt without asking again. Do not reuse an
answer about one particular task for a different task.

Choose one action. Fill unused lists with [] and unused reply with "".
For tasks, "kal" means tomorrow and "parso" or "parsu" means the day after tomorrow.

add: new things to do. Put one entry per task in items: "bring a bottle and a book"
is two entries. title is a short, clear rewrite in ${language}, without command or
time words and without invented details. due is "YYYY-MM-DD HH:MM", "YYYY-MM-DD" or "".

Splitting rules, which you must follow:
- Different things joined by "aur", "and", "," or "&" are separate items, one thing per title.
- One date for several things applies to each of them. "kal bottle aur kitab lani hai"
  gives two items: "Bring a bottle" (tomorrow), "Bring a book" (tomorrow).
- As many dates as things are matched in order. "knife aur diamond lana hai kal aur parsu"
  gives exactly two items: "Bring a knife" (tomorrow), "Bring a diamond" (day after).
  Never repeat both things on both dates.
- Keep one item only when the words name a single thing, such as "bread and butter sandwich".

update: complete, untick, rename, reschedule, move or postpone existing tasks. Put
every matching task in changes with its NEW title, due and done. Apply the request to
the values; never return them unchanged. Copy only the fields the user did not ask to change.
- "untick the coffee task" or "coffee wala untick kardo": that task with done false.
- "add 10 minutes to gym" with due "2027-01-01 18:00": due "2027-01-01 18:10".
- "move tomorrow's tasks to today": every task dated tomorrow gets today's date and
  keeps its time. Do this even if only one matches; do not ask which one.
- A thing that matches an existing task, even completed or in another language, said
  again with a time: update that task with done false. Do not add a copy.

delete: ids of every matching task. delete_all: only when asked to delete every task.

Never guess what to do. Words like "isko kar do", "do it" or "this one" name no action
and no task: use unknown, ask "What should I do?" with options "Complete" and
"Delete". After that answer, if the task is still not named, ask which task.

When you update a task because the user mentioned it again (not for a plain tick,
untick or time change of a named task), also write its title in ${language}.

If a new time the user gives is earlier than Now, use unknown and ask for a future time.
Also use unknown if the request or am/pm is unclear or nothing matches, and put one
short English question in reply, with 2 or 3 short likely answers in options, such
as "6:00 AM" and "6:00 PM", or "Yes" and "No". Otherwise options is [].
If the message contains "Question:" and "My answer:", the user has answered you.
Act on that answer and do not ask the same question again.`;

    const ask = () => fetch(
      `https://generativelanguage.googleapis.com/v1beta/models/${MODEL}:generateContent`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json", "x-goog-api-key": env.GEMINI_API_KEY },
        body: JSON.stringify({
          systemInstruction: { parts: [{ text: prompt }] },
          contents: [{ role: "user", parts: [{ text }] }],
          generationConfig: {
            responseMimeType: "application/json",
            responseJsonSchema: SCHEMA,
            thinkingConfig: { thinkingLevel: "low" },
          },
        }),
      },
    );

    let response = await ask();
    if (response.status === 500 || response.status === 503) {
      await new Promise((resolve) => setTimeout(resolve, 1500)); // busy: try once more
      response = await ask();
    }
    if (!response.ok) {
      const detail = await response.json().catch(() => ({}));
      const reason = String(detail.error?.message ?? "").slice(0, 200);
      return fail(response.status === 429 ? 429 : 502, `Gemini ${response.status}: ${reason}`);
    }

    const result = await response.json();
    const answer = result.candidates?.[0]?.content?.parts?.[0]?.text;
    if (!answer) return fail(502, "Empty AI answer");

    return new Response(answer, { headers: { "Content-Type": "application/json" } });
  },
};