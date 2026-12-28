/** Runs before every test file. */
import { beforeEach } from "vitest";

// jsdom opens at 1024 pixels, where the navigation starts collapsed. Test at the mockups' width.
window.innerWidth = 1600;

// jsdom does not implement modal dialogs. Focus and Escape inside a dialog need a real browser.
HTMLDialogElement.prototype.showModal ??= function (this: HTMLDialogElement) {
  this.open = true;
};
HTMLDialogElement.prototype.close ??= function (this: HTMLDialogElement) {
  this.open = false;
  this.dispatchEvent(new Event("close"));
};

// The mock API keeps its changes for the session, and every test starts a new one.
beforeEach(() => sessionStorage.clear());
