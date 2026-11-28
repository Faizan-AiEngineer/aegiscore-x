# Local deployment

The supported profile binds only to 127.0.0.1 through the launcher. Use the dedicated workspace directory, Windows user ACLs, and an explicit backup procedure. Review role assignment before sharing operator credentials. This profile stores key material in the state database. Move key custody, checkpoint anchors and evidence off-host with separately administered access for a pilot.

If either SQLite file is missing, startup stops. Preserve the surviving evidence database and verify it against a previously pinned public key:

```powershell
.\.venv\Scripts\python.exe -m scripts.verify_evidence .runtime/workspace/evidence.sqlite3 --sqlite --public-key <pinned-hex>
```

After an interrupted observation delivery, use the administrator's reconcile action. Long-term retention and cleanup require an independently governed external storage policy. The local ledger retains all events while its files persist.
