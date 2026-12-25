# Code rules

- Every function has a docstring that says why it exists and what it does, so the file can be read without the README.
- A `@tool` function's docstring is sent to the model. Keep it a short description of the tool, and put learning notes in `#` comments above it.
- Mark every function, and any other new block of logic, with a `#` step comment and a circled number (for example `# ⑩ Run one question`). Numbers continue across the files of a project, in the order the code is written.
