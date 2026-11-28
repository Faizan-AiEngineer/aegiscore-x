# Local installation

The v0.3.0 reference profile uses Windows PowerShell, Python 3.13, Node.js 24 with npm, and PostgreSQL 17.12. Use the [PostgreSQL quick start](../README.md#install-and-run-locally) to install and run the React console. The PostgreSQL [bootstrap guide](phase2/REPRODUCIBILITY_REPORT.md) provides the reference binary checksum. Chrome is required only for reproducing browser captures.

After initialization, open [the local operator console](http://127.0.0.1:8042/console/). Read the role credential from the access file created under the ignored PostgreSQL runtime workspace. The administrator registers agents and drafts contracts, the reviewer approves contracts, and agents use their own scoped credentials for typed operations. Keep access files and signing keys on the local machine and protect them with Windows ACLs.

## SQLite demonstration

From the repository root, create and initialize the smaller SQLite demonstration:

~~~powershell
& .\scripts\setup.ps1
.\.venv\Scripts\python.exe -m aegiscore serve --sqlite
~~~

Open [the SQLite console](http://127.0.0.1:8042). Its local role credentials, state, and signing ledger are under the ignored workspace. The [guided case study](CASE_STUDY.md) walks through a first session.

Use a separate runtime directory and port for parallel local workspaces. Preserve any existing local state when recovering from missing files. [Deployment notes](DEPLOYMENT.md)

