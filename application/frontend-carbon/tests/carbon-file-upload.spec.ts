import { expect, test } from "@playwright/test";
import path from "node:path";

test("uploads a mystery clip and completes the Carbon detective flow", async ({ page }) => {
  const clipPath = path.resolve(__dirname, "../../data/demo_clips/Adele-Rolling-in-the-Deep-clip.mp3");

  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Audio case board" })).toBeVisible();
  await expect(page.getByText("spectral-stat-v1")).toBeVisible();

  await page.locator('input[name="clip"]').setInputFiles(clipPath);
  await page.getByRole("button", { name: "Run detection" }).click();

  await expect(page.getByText("Adele - Rolling in the Deep").first()).toBeVisible();
  await expect(page.getByText("99% fingerprint").first()).toBeVisible();
  await expect(page.getByText("98% embedding").first()).toBeVisible();

  await page.getByLabel("What do you remember?").fill("Adele rolling chorus");
  await page.getByLabel("Mood or setting").fill("dramatic pop soul");
  await page.getByLabel("Era or context").fill("2010s");
  await page.getByLabel("Lyric fragment").fill("rolling in the deep");
  await page.getByRole("button", { name: "Save clues" }).click();

  await expect(page.getByText("Clues saved and current candidates reranked.")).toBeVisible();
  await expect(page.getByText(/% final/).first()).toBeVisible();
  await expect(page.getByText("98% embedding").first()).toBeVisible();

  await page.getByRole("button", { name: "Open Producer Lens" }).first().click();
  await expect(page.getByText("BPM104")).toBeVisible();
  await expect(page.getByText("KeyG")).toBeVisible();
  await expect(page.locator(".bars .bar")).toHaveCount(16);
});
