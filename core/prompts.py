"""Versioned research prompts. Every dispatched request stores the rendered text."""
import re


def statement(question: str, domain: str) -> str:
    if domain == "math":
        return (
            "Solve the problem from the statement alone. You may use offline Python and "
            "installed mathematical libraries on your own calculations. Do not access the "
            "network, source papers, benchmark or repository files, other runs, or other "
            "agents. Give a concise, checkable mathematical "
            "argument and put the requested exact answer on a line beginning 'FINAL: '. "
            "For an integer answer, write its decimal numeral on that line."
            "\n\nProblem:\n" + question
        )
    return (
        "Investigate the following question using the evidence and tools authorized in the "
        "question. Give your substantive finding, its scope and strongest supporting evidence. "
        "Put the conclusion on a line beginning 'FINAL: '.\n\nQuestion:\n" + question
    )


def opening(question: str, domain: str, adaptive: bool) -> str:
    prompt = statement(question, domain)
    if adaptive:
        prompt += (
            "\n\nYou own the result. If a specific uncertainty could materially change your "
            "conclusion, add a separate 'CHECK: ' line naming the observation, counterexample, "
            "or derivation that would distinguish the alternatives. Otherwise just submit."
        )
    return prompt


def driver(question: str, domain: str, previous: str, version: str) -> str:
    scope = ("You may test your own calculations in offline Python with installed mathematical "
             "libraries. Do not access the network, source papers, benchmark or repository files, "
             "other runs, or other agents."
             if domain == "math" else "Use only evidence and actions authorized by the question.")
    if version == "v1":
        instruction = (
            "You are the research driver. Examine the owner's result against the original "
            "question. If you can identify a substantive error or an unresolved step whose "
            "check could change the result, give that check and your evidence. If the result "
            "is sufficiently justified, describe the check that supports it."
        )
    else:
        instruction = (
            "You are the research driver. Identify the assumption on which the proposed "
            "conclusion actually turns. Try one independent derivation, boundary case, or "
            "counterexample that can distinguish it from a concrete alternative. Record "
            "the outcome you obtained. A different phrasing of the same argument gives no "
            "additional evidence. Ask the owner to investigate only if your finding or "
            "remaining gap could change the claim."
        )
    return (
        f"{instruction} {scope} End with exactly one line 'ACTION: ACCEPT' or "
        "'ACTION: PROBE'. The owner retains the scientific decision.\n\n"
        f"Original question:\n{question}\n\nOwner's unabridged submission:\n{previous}"
    )


def revisit(question: str, domain: str, previous: str, findings: str) -> str:
    return (
        statement(question, domain)
        + "\n\nYou retain ownership. Inspect the driver's evidence and check the affected "
          "step yourself. Keep or revise the result according to the mathematics or evidence. "
          "Give your corrected or reaffirmed argument and FINAL line. Use a CHECK line only "
          "if a distinct, consequential uncertainty still warrants another investigation."
        + f"\n\nYour previous submission:\n{previous}\n\nDriver's unabridged finding:\n{findings}"
    )


def final_line(text: str) -> str | None:
    for line in reversed(text.splitlines()):
        if line.startswith("FINAL:"):
            return line[len("FINAL:"):].strip() or None
    return None


def requested_check(text: str) -> str | None:
    for line in text.splitlines():
        if line.startswith("CHECK:"):
            check = line[len("CHECK:"):].strip()
            if check and check.lower().rstrip(".") not in {"none", "n/a", "no", "not needed"}:
                return check
    return None


def driver_action(text: str) -> str:
    actions = re.findall(r"^ACTION:[ \t]*(ACCEPT|PROBE)[ \t]*$", text, re.MULTILINE)
    # A malformed review cannot silently approve a result. The bounded owner turn
    # can consider the full text and decide whether it contains useful evidence.
    return actions[0] if len(actions) == 1 else "PROBE"
