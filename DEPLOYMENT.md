# Publish and verify the simulator

Share [waste-heat-converter.streamlit.app](https://waste-heat-converter.streamlit.app/) with teammates and judges. The public app runs from `main`. The setup steps below are for maintainers who need to reproduce the deployment.

## Before deployment

Use the root of this repository. The complete app is in the small tracked source files, CSS and Streamlit configuration. Python generates the process drawing and its animation. It has no external asset directory, local database or dependency on CAD software. Inputs, exported data and example results are simulated.

1. Install the versions in `requirements.txt` in a fresh Python 3.13 environment using the [README](README.md).
2. Run `python -m pip check` and `python -m unittest discover -s tests -v` with that environment active.
3. Confirm the **Verify simulator on Linux** workflow succeeds for the commit being deployed. It installs from the same manifest on Ubuntu, runs the tests and checks that Streamlit responds on its health endpoint.
4. Check the files being published with `git ls-files`. Keep private configuration, credentials, media and generated caches outside the repository.

## Deploy from GitHub

Use a GitHub account with admin access to the repository. Sign in to [Streamlit Community Cloud](https://share.streamlit.io/) and connect your GitHub account if prompted. See [Streamlit's GitHub connection guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/get-started/connect-your-github-account).

Choose **Create app** and select the option to deploy from GitHub. Enter these settings or paste the [entry point on GitHub](https://github.com/johnnguyenphuc01-max/Waste-Heat-Converter/blob/main/app.py).

| Field | Value |
| --- | --- |
| Repository | `johnnguyenphuc01-max/Waste-Heat-Converter` |
| Branch | `main` |
| Main file path | `app.py` |
| Advanced settings → Python version | `3.13` |
| Secrets | Leave blank |
| App URL | `waste-heat-converter.streamlit.app` for this deployment. Use a different available subdomain for a separate copy. |

Select **Deploy**. Wait for the dashboard to load. A build error is easiest to diagnose in the deployment logs. Check Python 3.13, the pinned requirements and the exact lowercase filename first. See the [deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) and [dependency guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies).

## Verify access independently

1. Open the app settings and check that **Sharing** allows public access. Copy the live HTTPS address ending in `.streamlit.app` from the deployed app. See [Streamlit's sharing guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app).
2. Open that URL in a signed-out browser, ideally on a second device using a different network. The public dashboard must work without the development computer or local server.
3. Check **Normal operation** for 470 kWth and 20 kWe. Select **Low waste heat** and verify that CV-201 shuts and factory generation falls to zero. Return to normal operation.
4. Verify the diagram, chart, history and CSV export. A new private browser session should start with its own history.
5. Share the verified app address with viewers. A local address such as `127.0.0.1` only works on the host computer.

## Updates

Test changes in a branch before merging to `main`. Review the Linux check and the deployment after each merge. Community Cloud follows the connected branch. If the change causes problems, revert the affected commit through GitHub and verify the restored app. The workflow checks code and startup. It does not control Streamlit publication.
