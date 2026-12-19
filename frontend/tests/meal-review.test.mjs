import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import ts from "typescript";

const source = await readFile(new URL("../src/services/mealReview.ts", import.meta.url), "utf8");
const { outputText } = ts.transpileModule(source, {
  compilerOptions: { target: ts.ScriptTarget.ES2020, module: ts.ModuleKind.ESNext },
});
const { previewNutrition } = await import(`data:text/javascript;base64,${Buffer.from(outputText).toString("base64")}`);

// Compare the same catalogue values the API sends with the authoritative Python
// resolver, covering every portion and every topping combination for all dishes.
const script = `
import json
from itertools import combinations
from backend.app.data.catalogue import load_catalogue
from backend.app.models.schemas import DishReviewOption, NutritionSelection, PortionSizeEnum
from backend.app.services.nutrition_service import resolve_nutrition

catalogue = load_catalogue()
groups = []
for dish_id, dish in catalogue.items():
    topping_ids = [topping['topping_id'] for topping in dish['toppings']]
    cases = []
    for portion in PortionSizeEnum:
        for count in range(len(topping_ids) + 1):
            for selected in combinations(topping_ids, count):
                estimate = resolve_nutrition(NutritionSelection(
                    dish_id=dish_id, portion=portion, topping_ids=list(selected),
                ), catalogue=catalogue).nutrition_estimation
                cases.append({
                    'portion': portion, 'topping_ids': selected,
                    'expected': {
                        'calories': estimate.calories.model_dump(mode='json'),
                        'macronutrients': estimate.macronutrients.model_dump(mode='json'),
                    },
                })
    groups.append({'dish': DishReviewOption.from_catalogue(dish).model_dump(mode='json'), 'cases': cases})
print(json.dumps(groups))
`;

const groups = JSON.parse(execFileSync("uv", ["run", "python", "-c", script], {
  cwd: fileURLToPath(new URL("../../", import.meta.url)),
  encoding: "utf8",
  maxBuffer: 8 * 1024 * 1024,
}));

let total = 0;
for (const { dish, cases } of groups) {
  for (const { portion, topping_ids, expected } of cases) {
    assert.deepEqual(previewNutrition(dish, portion, topping_ids), expected,
      `${dish.dish_id}/${portion}/${topping_ids.join(",")}`);
    total++;
  }
}

console.log(`Meal review nutrition matches the server resolver for ${total} selections across ${groups.length} dishes.`);
