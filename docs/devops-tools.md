# DevOps tools

Everything here works without AI. DVSynq reads what is on the screen and types commands at your prompt. **You press Enter.** Nothing runs on your servers by itself.

## Command library

Press **Ctrl+Shift+Q** for the **Commands** window. It has four pages: **Library**, **Build a command**, **My commands** and **Scripts**. The library has more than 160 commands: pods, logs, workloads, cluster, services, Helm, GitOps, containers, Linux, network, certificates, Git, Terraform and data. The [box at the top](getting-started.md#the-box-at-the-top) finds them too: start with `/` to see only commands, and press **→** to copy one or type it at the prompt.

1. Type a few words, such as `log restart` or `certificate`.
2. Check the fields. DVSynq offers the pods, namespaces, addresses, files and services it finds in the terminal.
3. Read the finished command and its colour, then press Enter to type it at the prompt.

![The command library with a command filled in from the pods on the screen](images/command-deck.webp)

**Copy** and **Save as snippet** are there too. Values with spaces or special characters are quoted, so the shell reads them as text. If the terminal is busy or there is already text at the prompt, the command is copied instead.

**My commands** lists what you saved, and your macros.

![My commands, with the colour of each one](images/my-commands.webp)

## Command builder

You know what you want, but not the options? Choose **Build a command** in the Commands window. It is also a tab of the [Help window](getting-started.md#help).

**1. Say what you want to do.** Choose a task, or type it in your own words, such as `logs of a pod` or `find big files`, and press Enter.

![Step 1: tasks in plain words, the most used first](images/command-builder.webp)

**2. Fill in.** Only what most people need is shown. One click takes a name from your screen, and a pod brings its namespace. **More options** and **Filter, sort or save the result** have the rest.

**3. Use the command.** It is ready below, with its colour. **Type at the prompt** puts it in your terminal, and you press Enter there. You can also copy it or save it as a snippet. **What does it do?** explains each step, without AI.

![Steps 2 and 3: the logs of a pod, filled in with one click](images/command-builder-fill.webp)

- Applying a file, deleting, Helm upgrades and rollbacks, and copying to another host start as **Only test**. Turn that off to do it for real. Scaling and restarting have no test.
- Your text is quoted for the shell. In paths, `~/` at the start and the wildcards `*` and `?` keep their meaning.
- The commands are for Linux shells. The explanation is short: check the options you do not know.

## Ctrl + click on the output

Hold **Ctrl** and click a name in the output: a pod, deployment, service, node, container, Helm release, address, systemd unit, image or file. The menu has the right commands for it, each with its colour. The namespace is taken from the same line.

![Commands for the failing pod, after Ctrl + click on its name](images/ctrl-click.webp)

## Output as a table or a tree

Press **Ctrl+Shift+9**, or right-click with Shift and choose **Last output as table or tree**. DVSynq takes the output of the last command, or the lines you selected.

- **Table:** click a heading to sort. Ages, sizes, percentages and restarts sort by value, so `90m` comes before `3d`. Filter with words, and leave rows out with `-word`. Copy as Markdown or JSON, or save as CSV. If the output has several tables, choose one above it.
- **JSON:** open branches and search keys and values. Click a name to copy its `jq` path.

![Pods as a table, sorted by restarts](images/output-table.webp)

![Deployments and services from one command, with a button for each table](images/output-two-tables.webp)

![JSON as a tree, with the paths that contain a word](images/output-json.webp)

## Check YAML before a commit

**Tools → Check YAML or a certificate** reads YAML before it goes to Git or to a cluster. It runs nothing and asks no cluster.

1. Paste the text, attach files or drop them on the window.
2. If you change something that already runs, add the **version before**.
3. Click a line number to see the line in the file.

![YAML that is broken inside a ConfigMap: the file itself is valid](images/yaml-check-inside.webp)

| DVSynq finds | Examples |
|---|---|
| Broken YAML, explained | Tabs, `{}` with lines under it, open quotes, wrong indentation, merge conflicts |
| Broken YAML inside a text block | `values.yaml: \|` in a ConfigMap. Git and Flux accept the file, and Helm fails later |
| Valid YAML that is wrong | A key that is there twice, `replicas` outside `spec`, numbers where Kubernetes wants text, a selector that does not fit the pods, a request above the limit |
| Changes that Kubernetes refuses | The pod template of a Job, the selector of a Deployment, most fields of a StatefulSet, a smaller volume |
| Flux | A missing `interval`, a HelmRelease that waits for itself, also in a circle through several files |
| Other risks | API versions that no longer exist, a Secret in plain text |

![A change of a Job that Kubernetes would refuse, found by comparing with the version before](images/yaml-check.webp)

Values of passwords and secrets are covered. In a pipeline, use `dvsynq check-yaml FILE --old OLD_FILE`.

> A file without remarks can still fail. DVSynq does not know your cluster, charts or policies, and it cannot read Helm templates before they are rendered. For the last word use `kubectl apply --dry-run=server`.

## Production guard

DVSynq asks before a red command runs on a production system. This covers typing, pasted lines, the shell history, the command bar and snippets.

![A production terminal with its red mark](images/production.webp)

| Command | To run it, type |
|---|---|
| Red, for example `systemctl restart nginx` | `yes` |
| Cannot be undone: a namespace, storage, a database, a disk, a folder tree | the name of the system |
| Red, for several terminals, production or not | the number of terminals |

- **Enter alone always means no.** Pressing it once too often cannot run anything.
- For `kubectl`, `helm`, `flux` and `oc` the question names the context and namespace. It says so when they are not known, or when the command leaves the namespace out.
- A context with a word such as `prod` counts as production on every tab.
- A rehearsal with `--dry-run` does not ask.
- A session is production when its name, folder or host contains a word such as `prod`, `prd` or `live`. Right-click a tab and choose **Production system** to set it yourself.
- To turn the questions off, see [Safe on or off](#safe-on-or-off).

The guard recognises commands by their text. It does not see into scripts, aliases, full-screen programs or prompts it does not know. It is a second look, not a protection: use the rights on your servers for that.

### Safe on or off

**Safe on** in the status bar, at the bottom right, turns all these questions off and on again. DVSynq starts with it on and remembers your choice.

![The status bar: Safe on, and Safe off with an amber background](images/safe-switch.webp)

| | **Safe on** | **Safe off** |
|---|---|---|
| Red command on production | Asks | Runs |
| Red command for several terminals | Asks for their number | Lists the terminals, as for any command |
| Several pasted lines | Shows them first | Pastes at once, as PuTTY does |
| New production server | Asks before it trusts the key | Shows the key |

These stay in both cases: a server whose key has changed, programs from an imported file, hidden characters in pasted text, and the approval of everything Brain does. Brain and imported files cannot use the switch.

## Time, context and jumping

| | |
|---|---|
| **Time** | The [info line](personalize.md#info-line) shows the running command and how long the last one took, its exit code if the shell reports it, and the errors in its output. If a command took more than 15 seconds and you are in another tab or program, a message tells you that it is finished. |
| **Kubernetes** | Each tab and the info line show the current [context and namespace](personalize.md#kubernetes-context-and-namespace). DVSynq does not ask the cluster. |
| **Ctrl+Alt+↑**, **Ctrl+Alt+↓** | Previous, next command in the output |
| **Ctrl+Alt+PgUp**, **Ctrl+Alt+PgDn** | Previous, next error |

![The info line with the place, the context, the last command and its errors](images/futuristic.webp)

These need a usual prompt that ends in `$`, `#`, `%`, `>` or `❯`.
