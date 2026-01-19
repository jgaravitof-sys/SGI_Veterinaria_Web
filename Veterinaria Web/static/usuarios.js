function toggleEditForm(userId) {
  const formRow = document.getElementById(`edit-form-${userId}`);
  if (!formRow) return;

  if (formRow.style.display === "none" || formRow.style.display === "") {
    formRow.style.display = "table-row";
  } else {
    formRow.style.display = "none";
  }
}
