from summarizer.models import Result


def result_to_markdown(result: Result) -> str:
    lines = [f"# {result.title}", "", f"Role: {result.role}. Source: {result.source}"]
    lines.append(f"{result.confirmed} of {result.total} claims confirmed against the page.")
    if result.truncated:
        lines.append("Based on the first part of the page only, the page was cut at the size limit.")

    evidence = []
    for section in result.sections:
        if section.kind == "grounded":
            lines += ["", f"## {section.heading}", ""]
            for item in section.items:
                evidence.append(item.quote)
                lines.append(f"- {item.text} [{len(evidence)}]")
        else:
            lines += ["", f"## {section.heading} (Draft)", ""]
            for item in section.items:
                note = " (uses a fact that was not confirmed)" if item.flagged else ""
                lines.append(f"- {item.text}{note}")

    if evidence:
        lines += ["", "## Evidence from the page", ""]
        lines += [f'{n}. "{quote}"' for n, quote in enumerate(evidence, start=1)]
    return "\n".join(lines) + "\n"
