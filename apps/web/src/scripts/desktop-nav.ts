let activeGroup: HTMLElement | undefined;
let pinned = false;

function closeGroup() {
  if (!activeGroup) return;

  const button = activeGroup.querySelector("button")!;
  const panel = document.getElementById(button.getAttribute("aria-controls")!)!;
  button.setAttribute("aria-expanded", "false");
  panel.hidden = true;
  activeGroup = undefined;
  pinned = false;
}

for (const group of document.querySelectorAll<HTMLElement>(
  "[data-nav-group]",
)) {
  const button = group.querySelector("button")!;
  const panel = document.getElementById(button.getAttribute("aria-controls")!)!;

  function openGroup(keepOpen: boolean) {
    if (activeGroup !== group) closeGroup();
    activeGroup = group;
    pinned = keepOpen;
    button.setAttribute("aria-expanded", "true");
    panel.hidden = false;
  }

  button.addEventListener("click", () => {
    if (activeGroup === group && pinned) closeGroup();
    else openGroup(true);
  });

  group.addEventListener("pointerenter", (event) => {
    if (
      event.pointerType === "mouse" &&
      !pinned &&
      !activeGroup?.contains(document.activeElement)
    ) {
      openGroup(false);
    }
  });
  group.addEventListener("pointerleave", (event) => {
    if (
      event.pointerType === "mouse" &&
      activeGroup === group &&
      !pinned &&
      !panel.contains(document.activeElement)
    ) {
      closeGroup();
    }
  });

  group.addEventListener("focusout", (event) => {
    if (
      activeGroup === group &&
      !group.contains(event.relatedTarget as Node | null)
    )
      closeGroup();
  });
}

document.addEventListener("pointerdown", (event) => {
  if (activeGroup && !activeGroup.contains(event.target as Node)) closeGroup();
});

document.addEventListener("keydown", (event) => {
  if (event.key !== "Escape" || !activeGroup) return;

  if (activeGroup.contains(document.activeElement))
    activeGroup.querySelector("button")!.focus();
  closeGroup();
  event.preventDefault();
});

// Tailwind's lg breakpoint controls both layouts.
const desktop = window.matchMedia("(min-width: 64rem)");
desktop.addEventListener("change", () => {
  closeGroup();
  if (desktop.matches)
    document.querySelector<HTMLDialogElement>("nav dialog[open]")?.close();
});
