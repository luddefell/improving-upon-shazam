import { expect, Page, test } from "@playwright/test";
import path from "node:path";

const clipPath = path.resolve(__dirname, "../../data/demo_clips/Adele-Rolling-in-the-Deep-clip.mp3");

test("renders an uncertain match state with model evidence", async ({ page }) => {
  await mockApi(page, {
    case_id: "case-uncertain",
    status: "uncertain_match",
    clip_fingerprints: 42,
    matches: [
      {
        track_id: "track-uncertain",
        title: "Maybe Song",
        display_title: "Maybe Artist - Maybe Song",
        filename: "Maybe Artist - Maybe Song.mp3",
        confidence: 0.32,
        embedding_score: 0.42,
        evidence: [
          "12 hashes agree on one time offset.",
          "Local spectral embedding similarity is 42%.",
        ],
      },
    ],
    notes: ["Top candidate is below confidence threshold at 32%."],
  });

  await submitClip(page);

  await expect(page.getByText("uncertain match")).toBeVisible();
  await expect(page.getByText("Uncertain match")).toBeVisible();
  await expect(page.getByText("32% fingerprint")).toBeVisible();
  await expect(page.getByText("42% embedding")).toBeVisible();
  await expect(page.getByText("Top candidate is below confidence threshold at 32%.")).toBeVisible();
});

test("renders a no-match state without falling back to the empty prompt", async ({ page }) => {
  await mockApi(page, {
    case_id: "case-no-match",
    status: "no_match",
    clip_fingerprints: 8,
    matches: [],
    notes: [
      "No catalog candidate collected enough aligned hashes.",
      "Ask clue questions or index more downloaded songs.",
    ],
  });

  await submitClip(page);

  await expect(page.getByText("no match")).toBeVisible();
  await expect(page.getByText("No confident match")).toBeVisible();
  await expect(page.getByText("No candidate collected enough aligned hashes.")).toBeVisible();
  await expect(page.getByText("Upload a clip to see ranked candidates.")).not.toBeVisible();
});

async function submitClip(page: Page) {
  await page.goto("/");
  await expect(page.getByText("24 spectral-stat-v1")).toBeVisible();
  await page.locator('input[name="clip"]').setInputFiles(clipPath);
  await page.getByRole("button", { name: "Run detection" }).click();
}

async function mockApi(page: Page, casePayload: unknown) {
  await page.route("**/api/catalog/stats", async (route) => {
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({
        indexed_tracks: 24,
        training_track_total: 354,
        unique_hashes: 157984,
        embedding_count: 24,
        embedding_model: "spectral-stat-v1",
        indexed_seconds_per_track: 18,
        index_size_mb: 10.9,
      }),
    });
  });
  await page.route("**/api/cases", async (route) => {
    if (route.request().method() === "POST") {
      await route.fulfill({
        contentType: "application/json",
        body: JSON.stringify(casePayload),
      });
      return;
    }
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({ cases: [], count: 0 }),
    });
  });
}
