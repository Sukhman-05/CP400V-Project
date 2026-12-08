# Campus Connect

A local student services prototype for CP400V. The browser submits a fictional request and retrieves it by ID. The path is Nginx → Python API → PostgreSQL. You need Docker Desktop with Compose, Terminal and a browser. There is no AWS account or paid deployment step.

## 1. Open the project and start Docker

1. Double-click the project ZIP in Finder. In the extracted project folder, locate the **Campus-Connect** folder containing `compose.yaml`.
2. Open **Applications → Docker** and wait for Docker Desktop to show that its engine is running. If Docker is missing or fails to open, use the [official Docker Desktop Mac installer](https://docs.docker.com/desktop/setup/install/mac-install/). In **Apple menu → About This Mac**, check **Chip** (Apple silicon) or **Processor** (Intel) and choose the matching installer. Open the downloaded DMG, drag **Docker** to **Applications**, then open it and finish the prompts.
3. Open **Terminal**. Type `cd ` (with a space), drag the extracted **Campus-Connect** folder into the Terminal window, then press Return. Run:

   ```sh
   pwd
   ls
   docker info --format '{{.ServerVersion}}'
   docker compose version
   ```

   Confirm that `ls` lists `compose.yaml`, `backend`, `database` and `frontend`. Docker should print both an engine and a Compose version before you continue.

4. Run these commands in that same Terminal:

   ```sh
   sh setup-local.sh
   docker compose config --quiet
   docker compose up -d --build --wait --wait-timeout 120
   docker compose ps
   ```

   The first command creates two random local-only passwords. The first image build needs internet access. After startup, expect `db` and `backend` to report **healthy**, and `frontend` to be running with a mapping like `127.0.0.1:8080->8080/tcp`. Only the frontend should have a host port mapping. Bare entries such as `5432/tcp` describe container ports and do not publish them.

## 2. Verify submission, lookup and persistence

1. Open [http://127.0.0.1:8080](http://127.0.0.1:8080). Choose **Advising**, type **Course planning question** as the subject and click **Submit request**.
2. Confirm **Request submitted** and **Status: Submitted**. Copy the complete **Request ID** from the receipt into a temporary note. Click **Check status** and confirm the same ID and subject appear.
3. To verify PostgreSQL directly, paste this command in Terminal:

   ```sh
   docker compose exec -T db psql -U postgres -d portal -c 'SELECT id, category, status, subject FROM requests ORDER BY created_at DESC LIMIT 5;'
   ```

   Locate the matching row. To check service requests in the logs, run `docker compose logs --tail=20 frontend backend` and look for a POST with **201** and a lookup GET with **200**.
4. In the same project folder, recreate the containers while retaining the volume:

   ```sh
   docker compose down
   docker compose up -d --wait --wait-timeout 120
   docker compose ps
   ```

5. Reload the page, paste the **original** ID into **Request ID**, and click **Check status** without submitting another request. The original row should still show **Submitted**. That confirms the named PostgreSQL volume retained data through container replacement.
6. To stop when done, run `docker compose down`. Keep the same `.secrets` folder if you reuse the volume. The initial database roles use those passwords. A volume-removal option such as `down -v` deletes saved requests.

## Troubleshooting

- **Cannot connect to Docker daemon** — Finish opening Docker Desktop and retry the engine version check. If a known-running Desktop engine uses another context, inspect `docker context ls` and select `desktop-linux` if it is listed as your Desktop context.
- **Port 8080 already in use** — Run `export PORTAL_PORT=8081` in the same Terminal, rerun `docker compose up -d --build --wait --wait-timeout 120`, and use [http://127.0.0.1:8081](http://127.0.0.1:8081).
- **Image pull or build error** — Confirm Docker can access the internet, then retry the startup command. Its build output names the image or command that failed.
- **A service is unhealthy or the page reports an error** — Run `docker compose ps -a` and `docker compose logs --tail=70 db backend frontend`. Confirm the two password files exist with `ls -l .secrets` without printing their contents, then check the first error in dependency order (db → backend → frontend). Recreating a secret file does not update the password inside an existing volume.

Submit the clean project archive or the original source files. The generated `.secrets` directory is for your machine only. The portal is a localhost demo with synthetic data, simple UUID lookup and no login.
