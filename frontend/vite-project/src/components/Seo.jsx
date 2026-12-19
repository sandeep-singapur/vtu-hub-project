import { useEffect } from "react";

const SITE_URL = "https://vtuhub-project.vercel.app";
const DEFAULT_KEYWORDS = "VTU notes, VTU study materials, Visvesvaraya Technological University, engineering notes, semester notes, student resources";
const DEFAULT_IMAGE = `${SITE_URL}/og-image.svg`;

function setMeta(attribute, key, content) {
  let element = document.head.querySelector(`meta[${attribute}="${key}"]`);
  if (!element) {
    element = document.createElement("meta");
    element.setAttribute(attribute, key);
    document.head.appendChild(element);
  }
  element.setAttribute("content", content);
}

export default function Seo({ title, description, path = "/", noindex = false, image = DEFAULT_IMAGE, structuredData }) {
  useEffect(() => {
    const canonicalUrl = `${SITE_URL}${path === "/" ? "/" : path.replace(/\/$/, "")}`;
    const robots = noindex ? "noindex, nofollow" : "index, follow, max-image-preview:large";
    document.title = title;
    setMeta("name", "description", description);
    setMeta("name", "keywords", DEFAULT_KEYWORDS);
    setMeta("name", "robots", robots);
    setMeta("property", "og:type", "website");
    setMeta("property", "og:site_name", "VTU Hub");
    setMeta("property", "og:title", title);
    setMeta("property", "og:description", description);
    setMeta("property", "og:url", canonicalUrl);
    setMeta("property", "og:image", image);
    setMeta("name", "twitter:card", "summary_large_image");
    setMeta("name", "twitter:title", title);
    setMeta("name", "twitter:description", description);
    setMeta("name", "twitter:image", image);

    let canonical = document.head.querySelector('link[rel="canonical"]');
    if (noindex) {
      canonical?.remove();
    } else {
      if (!canonical) {
        canonical = document.createElement("link");
        canonical.rel = "canonical";
        document.head.appendChild(canonical);
      }
      canonical.href = canonicalUrl;
    }

    let jsonLd = document.getElementById("site-structured-data");
    if (structuredData) {
      if (!jsonLd) {
        jsonLd = document.createElement("script");
        jsonLd.id = "site-structured-data";
        jsonLd.type = "application/ld+json";
        document.head.appendChild(jsonLd);
      }
      jsonLd.textContent = JSON.stringify(structuredData);
    } else {
      jsonLd?.remove();
    }
  }, [title, description, path, noindex, image, structuredData]);

  return null;
}
