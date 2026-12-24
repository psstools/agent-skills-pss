# Install

An agent finds skills in a folder of your project: Claude Code reads
`.claude/skills/`, Cursor `.cursor/skills/`, and several other agents
`.agents/skills/`. Installing means getting the skill folders there. Pick one way.

## With pip

Run this in your project's folder. It needs Python 3.8 or later.

```console
$ pip install agent-skills-pss
$ mkdir -p .claude/skills
$ python -c "from agent_skills_pss import get_skill_dirs; print(*get_skill_dirs(), sep='\n')" \
    | xargs -I{} ln -s {} .claude/skills/
$ ls .claude/skills
pss-coding-guidelines
pss-language-ref
pss-operation-model-create
pss-register-model-create
pssunit
```

The links point into the Python environment, so `pip install --upgrade
agent-skills-pss` updates the skills too. To commit the skills to your project,
copy them instead: replace `ln -s` with `cp -r`.

## With IVPM

[IVPM](https://github.com/fvutils/ivpm) makes the links for you, in
`.agents/skills`, `.claude/skills` and `.cursor/skills`. Name the package in
`ivpm.yaml`:

```yaml
package:
  name: my-model
  dep-sets:
    - name: default-dev
      deps:
        - name: agent-skills-pss
          src: pypi
```

```console
$ ivpm update
```

IVPM also links a skill of its own, `ivpm`.

## From a checkout

The skill folders are in `skills/` in the repository, ready to link or copy:

```console
$ git clone https://github.com/psstools/agent-skills-pss
$ ls agent-skills-pss/skills
pss-coding-guidelines
pss-language-ref
pss-operation-model-create
pss-register-model-create
pssunit
```

## Give the agent a checker

The skills work without other tools, but an agent that can check its own PSS makes
fewer mistakes. Install at least one:

```console
$ pip install pssparser      # finds errors in PSS source
$ pip install pssc           # runs and tests models; the pssunit skill needs it
```
