# AI-Generated Integration Builder

[Read the five-page submission (PDF)](output/pdf/Disha-CloudEagle-Integration-Builder.pdf) · [Open the live design](https://disha.iimbg.com/) · [Jump to the flow map](https://disha.iimbg.com/#flow)

A CloudEagle product concept for connecting a SaaS app from its API documentation. In the Calendly example, an IT admin decides what counts as usage, reviews a sample and asks a colleague to approve the integration.

| What to review | Where to start |
|---|---|
| Desktop and mobile design | [Download the clickable HTML](https://github.com/dishas2027d-star/cloudeagle-integration-builder/releases/latest/download/integration-builder.html) and open it in a browser. [Figma import extras](https://github.com/dishas2027d-star/cloudeagle-integration-builder/releases/latest/download/figma-extras.zip) include fonts, four smaller files and the links helper. |
| Safeguards | [Why the sandbox is mandatory, who approves and when to pause](SAFEGUARDS.md) |
| Working prototype | [Download the project](https://github.com/dishas2027d-star/cloudeagle-integration-builder/archive/refs/tags/v1.0.1.zip), unzip it and follow the [demo steps](#the-prototype). See [model choice and results](#which-ai-model). |

## The design

Open `design/integration-builder.html` in any browser. The map after the cover connects 36 product screens. Follow the orange cord for the main path, or click a branch to see what happens when a check fails. The file also includes two component sheets and switches to a phone layout on narrow screens.

### Bring it into Figma

These files are prepared for import. The links helper has been tested on simulated frames only.

1. Install Funnel Display, Funnel Sans and Red Hat Mono from the `Fonts` folder in the Figma extras. Quit and reopen Figma desktop.
2. In a new design file, run the [html.to.design](https://www.figma.com/community/plugin/1159123024924461424/html-to-design) plugin and open its **File** tab.
3. Drop in `design/integration-builder.html`. Keep the size at 1920 and the theme at Light. Tick the 390 phone size as well if you want the phone screens.
4. In the import options, turn **Use Autolayout** off so every piece stays where it was placed. Click **Proceed**.
5. In the Figma desktop app, choose **Plugins > Development > Import plugin from manifest**, pick `Clickable links helper/manifest.json` from the extras or `design/figma-plugin/manifest.json` from the project, and run **CloudEagle flow links**. It names the screens, lays them out by chapter and makes the buttons clickable when you press Play.

If the file is too heavy, import the four HTML files in `Smaller files` onto the same Figma page before running the helper. You can regenerate them with `python3 design/src/build.py some-folder`.

## Screens

| Group | Screens |
|---|---|
| Start here | Cover; The whole flow |
| 1. Home | Nothing connected yet; All integrations, map; All integrations, list |
| 2. Start | Paste a link; It already exists; The link can't be opened; Upload a file |
| 3. Read the docs | Reading; Check the plan; Edit the plan; Pip has a question |
| 4. Give access | Give read-only access; Where to get the token; Ask a Calendly admin; The token has the wrong permissions |
| 5. Build | Building; Built, and open to changes |
| 6. Test | Test running; Test passed; Pip is stuck; Something looks wrong |
| 7. Approve | Waiting for approval; The approver's page; Approve in Slack; Approve on a phone; The first 25 people |
| 8. Live | Overview; People; Sync history; Versions; Settings; Disconnect |
| 9. When something goes wrong | Paused by itself; Access is about to end |
| 10. Admin | Safety rules; Activity |
| 11. Components and assets | Pip and the artwork; Interface components |

People, companies and numbers on the screens are made up. The API change on screen 9.1 is an example. The Calendly endpoints, permissions and limits come from Calendly's public API docs (December 2026).

## The prototype

Run the following from the project root with Python 3.10 or newer on macOS or Linux. Keep the `design` and `prototype` folders together. Replay uses saved model responses and fetches Calendly’s public documentation over the internet. The generated Python code runs locally against a practice account. No API key or Calendly token is needed.

```
python3 prototype/run.py --brain replay
```

1. Open [localhost:4321](http://localhost:4321), use the prefilled Calendly link and keep the suggested counting rules.
2. Choose **Practice account**. Check access, build the integration and run the eight checks.
3. Review the sample, send it for approval and switch to **Daniel** in the bottom bar. Approve the first 25 people, then expand to everyone. Expect 61 of 248 people to have no meetings in the last 30 days.
4. Click **What if Calendly changes its API?** to see the sync pause without replacing the last good results.

To try the demo on a phone, add `--phone` and open the printed link on the same trusted Wi-Fi. To run the tests from the project root, use `(cd prototype && python3 -m unittest discover -s tests)`.

### Optional live model

Without an explicit `--brain` argument, the app can select the live API if it detects credentials. Live generation may incur charges. To opt in explicitly, run the following from the project root.

```
pip install -r prototype/requirements.txt
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
python3 prototype/run.py --brain api
```

### Which AI model

Claude Opus 5.6 plans, writes and repairs the integration. Claude Haiku 5.5 skims the list of docs pages first.

Each model planned and wrote the Calendly integration three times:

| Model | Passed | Average time | Approximate cost of a build |
|---|---|---|---|
| Claude Opus 5.6 | 3 of 3 | 71 seconds | $0.45 |
| Claude Sonnet 5.6 | 3 of 3 | 59 seconds | $0.23 |
| Claude Haiku 5.5 | 3 of 3 | 136 seconds | $0.03 |

Calendly's docs are clear, so this test doesn't separate them. Opus is the starting choice because a build happens once, costs under 50 cents, and leaves room for messier docs. That last part is a judgement, not a result. Before launch, run the same test on about 20 apps with worse docs and move to Sonnet if it keeps up.

### Not tested yet

- A real Calendly token. Everything ran on the practice account
- The Claude API with a real key. The live runs went through Claude Code
- Any app other than Calendly
- Linux

## Files

- `design/integration-builder.html`: every screen in one file, with fonts and images inside
- `design/assets`: the mascot, scenes, icons and portraits as separate images
- `design/src`: the source for each screen, the flow (`flow.py`) and the phone layout (`phone.css`). After a change, run `python3 design/src/build.py`. If a screen looks different, run `design/src/pictures.py` first to refresh the map
- `design/figma-plugin`: the helper that makes the imported screens clickable
- `prototype`: the working version, with tests in `prototype/tests`
