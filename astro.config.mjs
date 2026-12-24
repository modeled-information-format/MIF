import { defineConfig } from "astro/config";
import starlight from "@astrojs/starlight";
import starlightLlmsTxt from "starlight-llms-txt";
import astroMermaid from "astro-mermaid";

export default defineConfig({
  site: "https://mif-spec.dev",
  integrations: [
    astroMermaid(),
    starlight({
      plugins: [
        starlightLlmsTxt({
          projectName: "Modeled Information Format (MIF)",
          description:
            "Modeled Information Format (MIF): an open standard for portable AI memory",
          // The splash home page repeats /introduction/; keep one copy in
          // llms-small.txt. (llms-full.txt has no exclude option and carries
          // both until the home page is retired.)
          exclude: ["index"],
        }),
      ],
      title: "MIF",
      customCss: ["./src/styles/mif-brand.css", "./src/styles/site.css"],
      logo: {
        light: "./src/assets/logo-light.svg",
        dark: "./src/assets/logo-dark.svg",
        replacesTitle: true,
      },
      head: [
        {
          tag: "meta",
          attrs: {
            property: "og:image",
            content: "https://mif-spec.dev/og-image.jpg",
          },
        },
        {
          tag: "meta",
          attrs: {
            property: "og:image:width",
            content: "1280",
          },
        },
        {
          tag: "meta",
          attrs: {
            property: "og:image:height",
            content: "640",
          },
        },
        {
          tag: "meta",
          attrs: {
            name: "twitter:card",
            content: "summary_large_image",
          },
        },
        {
          tag: "meta",
          attrs: {
            name: "twitter:image",
            content: "https://mif-spec.dev/og-image.jpg",
          },
        },
      ],
      social: [
        {
          icon: "github",
          label: "GitHub",
          href: "https://github.com/modeled-information-format/MIF",
        },
      ],
      sidebar: [
        {
          label: "Overview",
          // The splash home page (index.mdx) shows the same text and has no
          // sidebar; /introduction/ is the page that stays when the org landing
          // page takes "/".
          items: [{ label: "Introduction", slug: "introduction" }],
        },
        {
          label: "Specification",
          items: [
            {
              label: "Core",
              items: [
                { label: "Overview", slug: "specification/overview" },
                { label: "File Format", slug: "specification/file-format" },
                { label: "Data Model", slug: "specification/data-model" },
              ],
            },
            {
              label: "Formats",
              items: [
                {
                  label: "Markdown Format",
                  slug: "specification/markdown-format",
                },
                {
                  label: "JSON-LD Format",
                  slug: "specification/json-ld-format",
                },
              ],
            },
            {
              label: "Data Types",
              items: [
                { label: "Entity Types", slug: "specification/entity-types" },
                {
                  label: "Relationship Types",
                  slug: "specification/relationship-types",
                },
              ],
            },
            {
              label: "Features",
              items: [
                {
                  label: "Temporal Model",
                  slug: "specification/temporal-model",
                },
                {
                  label: "Namespace Model",
                  slug: "specification/namespace-model",
                },
                { label: "Embeddings", slug: "specification/embeddings" },
                { label: "Provenance", slug: "specification/provenance" },
              ],
            },
            {
              label: "Reference",
              items: [
                {
                  label: "Conformance Levels",
                  slug: "specification/conformance",
                },
                {
                  label: "JSON-LD Context",
                  slug: "specification/json-ld-context",
                },
                { label: "Conversion Rules", slug: "specification/conversion" },
                { label: "Examples", slug: "specification/examples" },
                { label: "Security", slug: "specification/security" },
                { label: "Appendices", slug: "specification/appendices" },
                { label: "Namespace", slug: "ns" },
              ],
            },
          ],
        },
        {
          label: "MIF ecosystem",
          items: [
            { label: "MIF home", link: "https://modeled-information-format.github.io/" },
            { label: "Ecosystem docs", link: "https://modeled-information-format.github.io/docs/" },
            { label: "mif-rs", link: "https://modeled-information-format.github.io/mif-rs/" },
            { label: "mif-release", link: "https://modeled-information-format.github.io/mif-release/" },
            { label: "mif-retrieval", link: "https://modeled-information-format.github.io/mif-retrieval/" },
            { label: "mif-docs", link: "https://modeled-information-format.github.io/mif-docs-plugin/" },
            { label: "Ontology corpus", link: "https://modeled-information-format.github.io/ontologies/" },
            { label: "Plugin marketplace", link: "https://modeled-information-format.github.io/claude-code-plugins/" },
            { label: "Structured MADR", link: "https://smadr.dev/" },
          ],
        },
      ],
    }),
  ],
});
