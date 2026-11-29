# Intake

Setup follows the person. There is no default stack: the answers below set a **profile** (see `profiles/`), and the
profile decides the harness, model provider, memory store, connectors and approval rules. Write the result to
`config/profile.toml` in your repo: the choices and the reasons, never the data itself.

## The eight questions

1. **Who and what.** Is this for a business, a person, or a site? How many people and roles? What are the three to five
   jobs it should do first?
2. **Data.** What kinds of data will the agents touch? Name regulated data on its own: health information, payment
   card data, client legal files, children's data, employee records, financial account data.
3. **Rules you're under.** A health-privacy law, a professional board, a contract with a client, an insurer's
   requirement, or none you know of. Who is your compliance officer or counsel, if any?
4. **Accounts you already have.** Email and calendar, file storage, password manager, model-provider accounts, and any
   signed vendor agreements (for example business associate or data processing agreements).
5. **Where it runs, and which agent.** A cloud server, a machine you own (and its hardware), or a site with poor
   internet? Do you need GPUs? Which agent harnesses and plans do you already pay for or prefer?
6. **Budget.** Monthly, for the model, the server and add-ons. Any spend limit per instance.
7. **Who touches it.** Who approves posts, sends and payments? Who may see what? Are minors involved?
8. **Risk tolerance.** What must never happen (a wrong email to a patient, a post without review)? This sets the
   draft-first and approval rules.

## Compliance wording

We configure. Your compliance officer or counsel decides whether it meets your obligations. Nothing here is a
compliance claim. A profile whose research has not been read by counsel is not ready to use with regulated data.

## What the answers pick

See `profiles/README.md`.
