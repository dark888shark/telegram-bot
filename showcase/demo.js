const viewButtons = document.querySelectorAll("[data-view]");
const modelPhoto = document.querySelector("#model-photo");

for (const button of viewButtons) {
  button.addEventListener("click", () => {
    modelPhoto.dataset.view = button.dataset.view;
    for (const control of viewButtons) {
      control.setAttribute("aria-pressed", String(control === button));
    }
  });
}
