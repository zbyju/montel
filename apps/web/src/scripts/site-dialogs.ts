for (const trigger of document.querySelectorAll<HTMLButtonElement>(
  "[data-dialog-trigger]",
)) {
  const dialog = trigger.nextElementSibling;
  if (!(dialog instanceof HTMLDialogElement)) continue;

  trigger.addEventListener("click", () => dialog.showModal());

  let pointerStartedOnBackdrop = false;
  dialog.addEventListener("pointerdown", (event) => {
    pointerStartedOnBackdrop = event.target === dialog;
  });
  dialog.addEventListener("click", (event) => {
    if (pointerStartedOnBackdrop && event.target === dialog) dialog.close();
    pointerStartedOnBackdrop = false;
  });

  dialog.addEventListener("close", () => {
    pointerStartedOnBackdrop = false;
    if (trigger.getClientRects().length) trigger.focus({ preventScroll: true });
  });
}
