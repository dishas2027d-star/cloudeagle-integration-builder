# AI-Generated Integration Builder

A product design for CloudEagle: paste a link to any app's API docs, and AI writes, tests and runs the integration. Calendly is the worked example.

## Open the design in Figma

1. In Figma, run the **html.to.design** plugin and open its **File** tab.
2. Drop in `design/integration-builder.html`.
3. Keep the viewport at 1920 or 1440 and import.

You can also open the file in any browser.

## What's inside

| Screen | What it shows |
|---|---|
| 1. Start | Paste a link to the API docs |
| 2. Check the plan | What the AI understood, with the line in the docs it came from |
| 3. Give access | Read-only access, and what CloudEagle blocks |
| 4. Build | The six parts of the integration, with plain notes beside the code |
| 5. Test | A sandbox run on made-up people, then on 25 real ones |
| 6. Approve | A second person signs off and it starts small |
| 7. Live | Which seats nobody is using |
| 8. When something breaks | The sync stops itself and brings a tested fix |
| 9. All integrations | Every connected app by stage |
| 10. Components and assets | The mascot, icons, controls, colours and type |

People, companies and numbers on the screens are made up. The Calendly endpoints, permissions and limits come from Calendly's public API docs (December 2026).

## Change it

Edit the files in `design/src`, then run `python3 design/src/build.py`.
