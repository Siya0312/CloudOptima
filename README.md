# CloudOptima | Cloud Computing Lab 9 and 10

## Windows setup
Extract the whole folder. Install Python 3.12 with the launcher. Double-click Start_Windows.bat with internet access. Leave the terminal open and visit http://127.0.0.1:5000 after Flask starts. Create a demo account and sign in. Ctrl+C stops the server. Local records use instance/cloudoptima.db. The deployed app starts with a separate database.

For model checks run python test_simulator.py from this folder.

## Demonstration
Run and save the default scenario. Seed 20 fixes the workload. First Fit uses 222 host-minutes, so its cost is 222 × 24 / 60 = ₹88.80. Compare Round Robin and Least Loaded. Change the goal to Fastest finish and save again. All three tie at minute 96. Increase VM requests to 40 and set arrival gap to zero. Inspect the assignment table for queued jobs. Download the CSV and reopen an earlier run from history.

## Model
A discrete-event scheduler processes identical VM sizes with random job lengths. First Fit picks the earliest eligible host in list order. Round Robin cycles from the previous selection. Least Loaded picks the fewest running VMs and breaks ties by host number. Each VM fully occupies its requested cores. RAM and disk are reserved until completion. A heap releases capacity at completion events. Each policy takes O(V × H + V log V) time for V requests and H hosts.

Capacity is the minimum of the integer CPU, RAM and disk capacity ratios. All sites are identical with no transfer delays. A used host is powered from minute zero until its final completion. Idle power is 90 W and full power is 220 W, interpolated linearly. Energy in kWh equals watt-minutes divided by 60,000. CPU use is total busy core-minutes divided by powered core-minutes. Monetary rates and power values are illustrative. No real infrastructure is provisioned. Under these assumptions identical workloads have the same busy core-minutes, so less uptime reduces both cost and energy. Finish times can tie because placement does not change VM speed. Results identify the best of the three tested policies only.

## Practical 10 | PaaS deployment
1. Create a private GitHub repository called CloudOptima. Upload app.py, simulator.py, requirements.txt, Dockerfile, templates/index.html and ignore files. Keep Dockerfile at the repository root. Never upload .venv, instance, credentials or environment files.
2. At https://console.neon.tech create a PostgreSQL project. Use Connect and copy the full postgresql:// connection string including sslmode=require. Keep it private.
3. At https://dashboard.render.com create a Web Service connected to the repo. Select Docker, main branch and a unique service name. Leave root directory blank if Dockerfile is at the root. Review plan pricing before deploying.
4. Set DATABASE_URL to the private Neon connection string. Generate SECRET_KEY locally using py -c "import secrets;print(secrets.token_hex(32))" and store the output as a Render environment variable. Keep Docker command at default.
5. Deploy. Check logs for Gunicorn and the live status. Visit the public HTTPS address. Flask creates student and experiment tables automatically.
6. Capture repository structure, Neon overview, Docker configuration, masked variable names and deployment logs. Keep secrets out of screenshots.

## Practical 9 | SaaS verification
Use the HTTPS address in a private browser window. Register a fresh demo account. Repeat the demonstration above. Capture sign-in, settings, comparison, host chart, VM assignments, saved history and exported results. Verify isolation with a second account. In Neon inspect only non-sensitive records using SELECT id, student_id, goal FROM experiment;
Use the verified public root URL in the combined submission sheet. Localhost only works on your own machine.

Deployment references
https://render.com/docs/docker
https://neon.com/docs/connect/connect-from-any-app
