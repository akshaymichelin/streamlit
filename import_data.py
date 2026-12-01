import io
from urllib.parse import quote

import pandas as pd
import requests
import streamlit as st


st.set_page_config(page_title="GitHub Data Importer")
st.title("GitHub Data Importer")
st.write("Checks a GitHub folder for new or changed CSV and JSON files.")

with st.sidebar:
    st.header("GitHub source")
    owner = st.text_input("Repository owner")
    repo = st.text_input("Repository name")
    branch = st.text_input("Branch", value="main")
    folder = st.text_input("Folder path", help="Leave blank to check the repository root.")

# Add GITHUB_TOKEN to Streamlit Secrets; don't put the token in this code.
token = st.secrets["GITHUB_TOKEN"]


@st.fragment(run_every="60s")
def check_github_folder(owner, repo, branch, folder, token):
    if not owner or not repo or not branch:
        st.info("Enter the repository owner, name, and branch in the sidebar.")
        return

    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    folder_path = quote(folder.strip("/"), safe="/")
    api_url = (
        f"https://api.github.com/repos/{owner}/{repo}/contents/{folder_path}"
    )

    try:
        response = requests.get(
            api_url,
            headers=headers,
            params={"ref": branch},
            timeout=20,
        )
        response.raise_for_status()
        files = response.json()
    except requests.exceptions.RequestException as exc:
        st.error(f"Could not check GitHub: {exc}")
        return

    if not isinstance(files, list):
        st.error("That path didn't return a folder. Check the folder path and branch.")
        return

    if "seen_shas" not in st.session_state:
        st.session_state.seen_shas = {}
        st.session_state.pulled_files = {}

    changes = []

    for file_info in files:
        if file_info.get("type") != "file":
            continue

        path = file_info.get("path", "")
        if not path.lower().endswith((".csv", ".json")):
            continue

        sha = file_info["sha"]
        previous_sha = st.session_state.seen_shas.get(path)

        if previous_sha == sha:
            continue

        try:
            download = requests.get(
                file_info["download_url"],
                headers=headers,
                timeout=20,
            )
            download.raise_for_status()

            if path.lower().endswith(".csv"):
                data = pd.read_csv(io.BytesIO(download.content))
            else:
                data = download.json()

        except requests.exceptions.RequestException as exc:
            st.error(f"Could not download {path}: {exc}")
            continue
        except (ValueError, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
            st.error(f"Could not read {path}: {exc}")
            continue

        status = "New" if previous_sha is None else "Updated"
        changes.append(f"{status}: {path}")
        st.session_state.seen_shas[path] = sha
        st.session_state.pulled_files[path] = data

    if changes:
        st.success("Pulled files:\n\n" + "\n\n".join(changes))
    else:
        st.caption("No new or changed CSV/JSON files found.")

    pulled_files = st.session_state.pulled_files
    if pulled_files:
        selected = st.selectbox("Preview an imported file", sorted(pulled_files))
        data = pulled_files[selected]

        if selected.lower().endswith(".csv"):
            st.dataframe(data, use_container_width=True)
        else:
            st.json(data)


check_github_folder(owner, repo, branch, folder, token)
