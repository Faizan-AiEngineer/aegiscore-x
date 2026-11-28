import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { Badge, Select, Table } from "./components";

describe("accessible security controls", () => {
  it("labels dropdowns and exposes table column headers", () => {
    const page = renderToStaticMarkup(<>
      <Select name="mode" title="Evidence mode" choices={[["strict", "Strict"]]} />
      <Table entries={[{status:"blocked"}]} columns={[["Decision","status"]]} />
    </>);
    expect(page).toContain('aria-label="Evidence mode"');
    expect(page).toContain('scope="col"');
    expect(page).toContain('badge danger');
  });
  it("escapes untrusted receipt labels", () => {
    expect(renderToStaticMarkup(<Badge>{"<untrusted>"}</Badge>)).toContain("&lt;untrusted&gt;");
  });
});
