"""Deleting abandoned documents and keeping disk use within a limit.

It exists because a public app fills its disk with files whose owners never return.
"""

# ⑫ Import time, file removal and the storage functions.
import os
import shutil
import time
from pathlib import Path

from chat_pdf.answering import providers
from chat_pdf.documents import rag

# ⑮ The most space all kept PDFs may take, in MB.
MAX_TOTAL_MB = int(os.getenv("MAX_TOTAL_MB", "2000"))


# ㉘ Say how long unused documents are kept.
def days_to_keep():
    """What: DOC_TTL_DAYS if set, else 7 on a shared app and for ever on your own machine.

    Why: on your own computer nothing should disappear on its own.

    @return: Days, where 0 means never delete
    """
    return int(os.getenv("DOC_TTL_DAYS", "7" if providers.is_shared() else "0"))


# ㊳ Note that a user was here.
def touch(folder_of_user):
    """What: updates the user's "last seen" file.

    Why: expiry counts from the last visit, not from the upload.

    @param folder_of_user: The user's PDF folder
    """
    if folder_of_user.is_dir():
        (folder_of_user / ".seen").touch()


# ㉗ Delete users who have been away too long.
def expire(folder=rag.DB_DIR, days=None):
    """What: removes the kept PDFs and collections of users not seen for the given days.

    Why: abandoned documents are a privacy risk and take up space.

    @param folder: Database folder
    @param days: Days of absence. days_to_keep() when not given
    @return: How many users were removed
    """
    days = days_to_keep() if days is None else days
    if not days:
        return 0
    removed = 0
    for user_folder in Path(folder, "pdfs").glob("*"):
        seen = user_folder / ".seen"
        if (seen if seen.exists() else user_folder).stat().st_mtime > time.time() - days * 86400:
            continue
        db = rag.open_collection("user-" + user_folder.name + rag.collection_suffix(), folder)
        ids = db.get()["ids"]
        if ids:
            db.delete(ids=ids)
        shutil.rmtree(user_folder)
        removed += 1
    return removed


# ㊺ Check whether another file fits.
def disk_full(new_bytes, folder=rag.DB_DIR):
    """What: true if adding the file would pass the total limit.

    Why: per-user limits do not stop many users from filling the disk.

    @param new_bytes: Size of the new file
    @param folder: Database folder
    @return: True or False
    """
    used = sum(f.stat().st_size for f in Path(folder, "pdfs").rglob("*") if f.is_file())
    return used + new_bytes > MAX_TOTAL_MB * 1024 * 1024
