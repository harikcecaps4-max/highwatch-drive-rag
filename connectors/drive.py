import sys
from google.oauth2 import service_account
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]
FOLDER = "application/vnd.google-apps.folder"

def client():
    creds = service_account.Credentials.from_service_account_file(
        "credentials.json", scopes=SCOPES)
    return build("drive", "v3", credentials=creds)

def list_files(drive, folder_id, path=""):
    """Return every file in the folder and its subfolders."""
    files, token = [], None
    while True:
        res = drive.files().list(
            q=f"'{folder_id}' in parents and trashed=false",
            fields="nextPageToken, files(id,name,mimeType,modifiedTime)",
            pageSize=1000, pageToken=token).execute()
        for f in res["files"]:
            if f["mimeType"] == FOLDER:
                files += list_files(drive, f["id"], path + f["name"] + "/")
            else:
                files.append({**f, "path": path + f["name"]})
        token = res.get("nextPageToken")
        if not token:
            return files

if __name__ == "__main__":
    found = list_files(client(), sys.argv[1])
    for f in found:
        print(f["path"], "|", f["mimeType"])
    print(len(found), "files")