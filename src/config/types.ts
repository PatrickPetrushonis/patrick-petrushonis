// One tab of a TabGroup and the panel it opens. `image` is a path under public/ and `details` is
// an HTML fragment, rendered with set:html.
export interface TabEntry {
  id: string;
  title: string;
  image: string;
  details: string;
}
