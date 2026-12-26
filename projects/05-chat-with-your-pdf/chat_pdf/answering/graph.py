"""Graph RAG: who and what is related to what, taken from a document by the model.

It exists for questions such as "who reports to X", where the answer is a chain of links, not one passage.
"""

# (71) Import JSON storage and the prompt template.
import json

from langchain_core.prompts import ChatPromptTemplate

from chat_pdf.documents import pages
from chat_pdf.documents import rag

# (72) Limits and the instruction. Each chunk costs one model call, so building is opt-in and capped.
MAX_CHUNKS = 30
MAX_FACTS = 40
EXTRACT_PROMPT = ChatPromptTemplate.from_template(
    "List the relationships stated in the text, one per line, as: subject | relation | object\n"
    "Use short names. Only what the text says. If there are none, reply NONE.\n\nText:\n{text}")


# (73) Ask the model for the relationships in one document and save them.
def build(user_id, file, llm, folder=rag.DB_DIR):
    """What: reads the kept PDF, extracts "subject | relation | object" lines and stores them beside it.

    Why: the links are found once, so questions can follow them without new calls.

    @param user_id: The user's id
    @param file: Name of a stored file
    @param llm: The language model
    @param folder: Folder where the database is saved
    @return: The number of relationships, and whether the document was cut at the cap
    """
    path = pages.pdf_path(user_id, file, folder)
    if not path.exists():
        raise ValueError(f"{file}: no kept copy. Upload it again first.")
    chunks = rag.load_chunks(path)
    facts = []
    for chunk in chunks[:MAX_CHUNKS]:
        for line in (EXTRACT_PROMPT | llm).invoke({"text": chunk["text"]}).content.splitlines():
            parts = [part.strip(" -*`") for part in line.split("|")]
            if len(parts) == 3 and all(parts):
                facts.append({"subject": parts[0], "relation": parts[1], "object": parts[2],
                              "file": file, "page": chunk["page"], "text": chunk["text"]})
    path.with_suffix(".graph.json").write_text(json.dumps(facts))
    return len(facts), len(chunks) > MAX_CHUNKS


# (74) Follow the links that start at anything the question names.
def facts_for(user_id, question, folder=rag.DB_DIR, hops=2):
    """What: finds names from the graph in the question and collects their links, two steps out.

    Why: the second step is what plain passage search cannot do.

    @param user_id: The user's id
    @param question: The question
    @param folder: Folder where the database is saved
    @param hops: How many links to follow
    @return: A list of facts, each with a readable "line", file, page and passage text
    """
    everything = []
    for path in pages.pdf_path(user_id, "x", folder).parent.glob("*.graph.json"):
        everything += json.loads(path.read_text())
    lower = question.lower()
    names = {end.lower() for fact in everything for end in (fact["subject"], fact["object"])
             if len(end) > 2 and end.lower() in lower}
    chosen = []
    for _ in range(hops):
        new = [f for f in everything if f not in chosen and {f["subject"].lower(), f["object"].lower()} & names]
        chosen += new
        names |= {end.lower() for f in new for end in (f["subject"], f["object"])}
    return [{**f, "line": f"[{f['file']}, page {f['page']}] {f['subject']} {f['relation']} {f['object']}"}
            for f in chosen[:MAX_FACTS]]
