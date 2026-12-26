# AI-Generated Integration Builder

A product design for CloudEagle: paste a link to any app's API docs, and AI writes, tests and runs the integration. Calendly is the worked example.

## Open the design in Figma

1. In Figma, run the **html.to.design** plugin and open its **File** tab.
2. Drop in `design/integration-builder.html`.
3. Keep the viewport at 1920 or 1440 and import.

You can also open the file in any browser.

## Screens

| Group | Screens |
|---|---|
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

## Files

- `design/integration-builder.html`: every screen in one file, with fonts and images inside
- `design/assets`: the mascot, scenes, icons and portraits as separate images
- `design/src`: the source for each screen. After a change, run `python3 design/src/build.py`
