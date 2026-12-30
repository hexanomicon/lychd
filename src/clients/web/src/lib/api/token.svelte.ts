/** The operator token that Altar sends to Vessel. It is kept until the browser tab closes. */
const KEY = "altar-operator-token";

export class OperatorToken {
  /** The token, or an empty string while there is none. */
  value = $state(sessionStorage.getItem(KEY) ?? "");
  /** Whether Vessel refused the last token. */
  refused = $state(false);

  use(value: string): void {
    sessionStorage.setItem(KEY, value);
    this.value = value;
    this.refused = false;
  }

  /** Forget a token that Vessel refused. */
  refuse(): void {
    sessionStorage.removeItem(KEY);
    this.value = "";
    this.refused = true;
  }
}
