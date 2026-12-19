// Generated from FastAPI OpenAPI. Run npm run generate:types to update.
export interface paths {
    "/api/v1/meals/scan": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Scan Meal */
        post: operations["scan_meal_api_v1_meals_scan_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/meals/scan/{scan_id}/reject": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Reject Dish */
        post: operations["reject_dish_api_v1_meals_scan__scan_id__reject_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/meals/confirm": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Confirm Meal */
        post: operations["confirm_meal_api_v1_meals_confirm_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/meals": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Meals */
        get: operations["list_meals_api_v1_meals_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/summary/daily": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Daily Summary */
        get: operations["daily_summary_api_v1_summary_daily_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/catalogue/dishes": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Catalogue Dishes */
        get: operations["catalogue_dishes_api_v1_catalogue_dishes_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
        /** ApiErrorDetail */
        ApiErrorDetail: {
            /** Code */
            code: string;
            /** Message */
            message: string;
        };
        /** ApiErrorResponse */
        ApiErrorResponse: {
            error: components["schemas"]["ApiErrorDetail"];
        };
        /** Body_scan_meal_api_v1_meals_scan_post */
        Body_scan_meal_api_v1_meals_scan_post: {
            /**
             * Image
             * Format: binary
             */
            image: string;
            /**
             * Use Photo Anyway
             * @default false
             */
            use_photo_anyway?: boolean;
        };
        /**
         * CalorieRange
         * @description Range estimation of energy value based on dish category tolerance.
         */
        CalorieRange: {
            /**
             * Min Kcal
             * @description Mức calo chặn dưới (min)
             */
            min_kcal: number;
            /**
             * Nominal Kcal
             * @description Mức calo danh định tiêu chuẩn (nominal)
             */
            nominal_kcal: number;
            /**
             * Max Kcal
             * @description Mức calo chặn trên (max)
             */
            max_kcal: number;
            /**
             * Tolerance Percentage
             * @description Biên độ dung sai áp dụng (ví dụ 12.0 cho món khô, 20.0 cho món nước)
             */
            tolerance_percentage: number;
        };
        /** CatalogueDishSummary */
        CatalogueDishSummary: {
            /** Dish Id */
            dish_id: string;
            /** Dish Name */
            dish_name: string;
            dish_type: components["schemas"]["DishTypeEnum"];
            /** Toppings */
            toppings: components["schemas"]["CatalogueToppingName"][];
        };
        /**
         * CatalogueTopping
         * @description Catalogue topping with unrounded nutrition contributions.
         */
        CatalogueTopping: {
            /**
             * Topping Id
             * @description Mã topping trong CSDL dinh dưỡng
             */
            topping_id: string;
            /**
             * Name
             * @description Tên tiếng Việt hiển thị cho người dùng
             */
            name: string;
            /**
             * Additional Calories
             * @description Năng lượng bổ sung khi chọn topping này (kcal)
             */
            additional_calories: number;
            /** @description Macros bổ sung của topping */
            additional_macronutrients?: components["schemas"]["MacronutrientAmounts"] | null;
        };
        /** CatalogueToppingName */
        CatalogueToppingName: {
            /** Topping Id */
            topping_id: string;
            /** Name */
            name: string;
        };
        /**
         * ConfirmMealRequest
         * @description Payload sent by Client when user confirms/adjusts the meal in Human-in-the-Loop screen.
         *
         *     Endpoint: POST /api/v1/meals/confirm.
         */
        ConfirmMealRequest: {
            /**
             * Scan Id
             * @description Mã phiên scan tương ứng (nếu có)
             */
            scan_id?: string | null;
            /**
             * Dish Id
             * @description Mã món ăn trong danh mục, hoặc null nếu món chưa được hỗ trợ
             */
            dish_id?: string | null;
            /**
             * Dish Name
             * @description Tên món ăn xác nhận
             */
            dish_name: string;
            /**
             * @description Kích thước khẩu phần người dùng chốt (small, standard, large)
             * @default standard
             */
            selected_portion?: components["schemas"]["PortionSizeEnum"];
            /**
             * Selected Toppings
             * @description Danh sách topping_id người dùng đã chọn / bật
             */
            selected_toppings?: string[];
            /**
             * User Note
             * @description Ghi chú cá nhân của người dùng về bữa ăn
             */
            user_note?: string | null;
            /**
             * Custom Calories
             * @description Trường hợp người dùng muốn ghi đè calo thủ công
             */
            custom_calories?: number | null;
        };
        /**
         * ConfirmMealResponse
         * @description The confirmed meal returned by POST /api/v1/meals/confirm.
         */
        ConfirmMealResponse: {
            /**
             * Meal Id
             * @description ID bản ghi bữa ăn đã lưu trong CSDL
             */
            meal_id: string;
            /**
             * Logged At
             * @description Thời điểm ghi nhận ISO 8601
             */
            logged_at: string;
            /**
             * Dish Id
             * @description Mã món ăn, hoặc null nếu món chưa được hỗ trợ
             */
            dish_id: string | null;
            /**
             * Dish Name
             * @description Tên món ăn
             */
            dish_name: string;
            /** @description Khẩu phần chốt cho món trong danh mục */
            portion: components["schemas"]["PortionSizeEnum"] | null;
            /**
             * Confirmed Calories
             * @description Lượng calo cuối cùng được lưu
             */
            confirmed_calories: number;
            /** @description Macros cho món trong danh mục */
            confirmed_macronutrients: components["schemas"]["MacroNutrients"] | null;
            /** Applied Toppings */
            applied_toppings?: string[];
            /**
             * Status
             * @description Trạng thái bữa ăn
             * @default confirmed
             */
            status?: string;
        };
        /**
         * DailyMealLogResponse
         * @description Meals and the summary derived from the same saved rows.
         */
        DailyMealLogResponse: {
            /** Meals */
            meals: components["schemas"]["MealHistoryEntry"][];
            summary: components["schemas"]["DailySummaryResponse"];
        };
        /**
         * DailySummaryResponse
         * @description Saved nutrition totals for one local calendar day.
         */
        DailySummaryResponse: {
            /**
             * Date
             * Format: date
             */
            date: string;
            /** Timezone */
            timezone: string;
            /** Meal Count */
            meal_count: number;
            /** Calories */
            calories: number;
            macronutrients: components["schemas"]["MacroNutrients"];
            /** Meals Without Macros */
            meals_without_macros: number;
        };
        /**
         * DetectedComponent
         * @description Individual food component or ingredient recognized by VLM in the image.
         */
        DetectedComponent: {
            /**
             * Name
             * @description Tên thành phần nhận diện được trong ảnh (ví dụ: 'thịt bò tái', 'sườn nướng', 'bánh phở')
             */
            name: string;
            /**
             * Estimated Gram
             * @description Ước lượng khối lượng (gam) nếu mô hình phán đoán được
             */
            estimated_gram?: number | null;
            /**
             * Notes
             * @description Ghi chú thêm về trạng thái chế biến hoặc tính chất (ví dụ: 'nướng xém cạnh', 'chần tái')
             */
            notes?: string | null;
        };
        /**
         * DishAlternative
         * @description One other catalogue dish suggested by Jev.
         */
        DishAlternative: {
            /** Dish Id */
            dish_id: string;
            /** Dish Name */
            dish_name: string;
            /** Score */
            score: number;
        };
        /**
         * DishReviewOption
         * @description Catalogue values for local meal review without rounding the base nutrition.
         */
        DishReviewOption: {
            /** Dish Id */
            dish_id: string;
            /** Dish Name */
            dish_name: string;
            dish_type: components["schemas"]["DishTypeEnum"];
            /** Base Calories */
            base_calories: number;
            base_macronutrients: components["schemas"]["MacronutrientAmounts"];
            portion_coefficients: components["schemas"]["PortionCoefficients"];
            /** Tolerance Percentage */
            tolerance_percentage: number;
            /** Toppings */
            toppings: components["schemas"]["CatalogueTopping"][];
        };
        /**
         * DishTypeEnum
         * @description Vietnamese dish categorization used to determine tolerance ranges.
         *
         *     - dry_dish: Cơm tấm, bún thịt nướng, bánh mì... (tolerance ±12%)
         *     - soup_dish: Phở, bún bò, bánh canh, hủ tiếu nước... (tolerance ±20%)
         *     - snack: Gỏi cuốn, nem rán, bánh tráng trộn... (tolerance ±12%)
         *     - drink: Trà sữa, cà phê, nước mía... (tolerance ±10%)
         * @enum {string}
         */
        DishTypeEnum: "dry_dish" | "soup_dish" | "snack" | "drink";
        /**
         * MacroNutrients
         * @description Macronutrients composition (Protein, Carbs, Fat, Fiber in grams).
         */
        MacroNutrients: {
            /**
             * Protein G
             * @description Chất đạm (protein) tính bằng gam
             */
            protein_g: number;
            /**
             * Carbs G
             * @description Chất đường bột (carbohydrates) tính bằng gam
             */
            carbs_g: number;
            /**
             * Fat G
             * @description Chất béo (lipid) tính bằng gam
             */
            fat_g: number;
            /**
             * Fiber G
             * @description Chất xơ tính bằng gam
             */
            fiber_g?: number | null;
        };
        /**
         * MacronutrientAmounts
         * @description Unrounded macronutrient amounts in grams.
         */
        MacronutrientAmounts: {
            /**
             * Protein G
             * @description Chất đạm (protein) tính bằng gam
             */
            protein_g: number;
            /**
             * Carbs G
             * @description Chất đường bột (carbohydrates) tính bằng gam
             */
            carbs_g: number;
            /**
             * Fat G
             * @description Chất béo (lipid) tính bằng gam
             */
            fat_g: number;
            /**
             * Fiber G
             * @description Chất xơ tính bằng gam
             */
            fiber_g?: number | null;
        };
        /**
         * MealHistoryEntry
         * @description Saved meal with journal display metadata.
         */
        MealHistoryEntry: {
            /**
             * Meal Id
             * @description ID bản ghi bữa ăn đã lưu trong CSDL
             */
            meal_id: string;
            /**
             * Logged At
             * @description Thời điểm ghi nhận ISO 8601
             */
            logged_at: string;
            /**
             * Dish Id
             * @description Mã món ăn, hoặc null nếu món chưa được hỗ trợ
             */
            dish_id: string | null;
            /**
             * Dish Name
             * @description Tên món ăn
             */
            dish_name: string;
            /** @description Khẩu phần chốt cho món trong danh mục */
            portion: components["schemas"]["PortionSizeEnum"] | null;
            /**
             * Confirmed Calories
             * @description Lượng calo cuối cùng được lưu
             */
            confirmed_calories: number;
            /** @description Macros cho món trong danh mục */
            confirmed_macronutrients: components["schemas"]["MacroNutrients"] | null;
            /** Applied Toppings */
            applied_toppings?: string[];
            /**
             * Status
             * @description Trạng thái bữa ăn
             * @default confirmed
             */
            status?: string;
            /** Topping Names */
            topping_names: string[];
            /** Calories Overridden */
            calories_overridden: boolean;
            /** User Note */
            user_note: string | null;
        };
        /**
         * NutritionEstimation
         * @description Complete nutritional output resolved from FCT database and user portion.
         */
        NutritionEstimation: {
            calories: components["schemas"]["CalorieRange"];
            macronutrients: components["schemas"]["MacroNutrients"];
            /**
             * Weight Gram
             * @description Khối lượng ước tính tổng thể (gam)
             */
            weight_gram: number;
            /** @description Khẩu phần đã áp dụng */
            portion_applied: components["schemas"]["PortionSizeEnum"];
            /**
             * Portion Multiplier
             * @description Hệ số khẩu phần (0.8, 1.0, 1.3)
             */
            portion_multiplier: number;
            /**
             * Applied Toppings
             * @description Danh sách topping_id đã được tính vào calo tổng
             */
            applied_toppings?: string[];
        };
        /** PortionCoefficients */
        PortionCoefficients: {
            /** Small */
            small: number;
            /** Standard */
            standard: number;
            /** Large */
            large: number;
        };
        /**
         * PortionSizeEnum
         * @description Portion size estimation for Vietnamese dishes.
         *
         *     Coefficients: small = 0.8x, standard = 1.0x, large = 1.3x.
         * @enum {string}
         */
        PortionSizeEnum: "small" | "standard" | "large";
        /**
         * RejectDishRequest
         * @description The catalogue dish the user identified as incorrect.
         */
        RejectDishRequest: {
            /** Rejected Dish Id */
            rejected_dish_id: string;
        };
        /**
         * ScanResponse
         * @description Response returned by POST /api/v1/meals/scan.
         */
        ScanResponse: {
            /**
             * Scan Id
             * @description UUID định danh phiên quét ảnh này
             */
            scan_id: string;
            /**
             * Status
             * @default recognized
             * @enum {string}
             */
            status?: "recognized" | "unsupported" | "needs_retake" | "uncertain";
            /** Dish Id */
            dish_id?: string | null;
            /** Dish Name */
            dish_name?: string | null;
            /**
             * Image Url
             * @description URL ảnh JPEG đã chuẩn hóa trên máy chủ
             */
            image_url?: string | null;
            /** @description Kết quả nhận diện trực quan từ AI Core */
            vlm_analysis?: components["schemas"]["VLMMealAnalysis"] | null;
            /** @description Kết quả suy luận calo & macros từ CSDL FCT chuẩn */
            nutrition_estimation?: components["schemas"]["NutritionEstimation"] | null;
            /**
             * Available Toppings
             * @description Danh sách topping của món ăn để người dùng bật/tắt trên giao diện
             */
            available_toppings?: components["schemas"]["ToppingOption"][];
            /**
             * Processing Time Ms
             * @description Tổng thời gian xử lý toàn trình (ms)
             */
            processing_time_ms?: number | null;
            /**
             * Provider Used
             * @description Tên mô hình AI đã xử lý request (ví dụ: 'gemini-2.5-flash', 'openai-fallback')
             */
            provider_used?: string | null;
            /** Source */
            source?: ("jev" | "vlm") | null;
            /** Alternatives */
            alternatives?: components["schemas"]["DishAlternative"][];
            /** Review Options */
            review_options?: components["schemas"]["DishReviewOption"][];
            /**
             * Needs Retake
             * @default false
             */
            needs_retake?: boolean;
            /** Retake Reason */
            retake_reason?: ("blurry" | "dark" | "not_food" | "multiple_dishes" | "unusable") | null;
            /** Unsupported Dish Name */
            unsupported_dish_name?: string | null;
            /** Note */
            note?: string | null;
        };
        /**
         * ToppingOption
         * @description Topping option presented to the user for interactive confirmation.
         */
        ToppingOption: {
            /**
             * Topping Id
             * @description Mã topping trong CSDL dinh dưỡng
             */
            topping_id: string;
            /**
             * Name
             * @description Tên tiếng Việt hiển thị cho người dùng
             */
            name: string;
            /**
             * Additional Calories
             * @description Năng lượng bổ sung khi chọn topping này (kcal)
             */
            additional_calories: number;
            /** @description Macros bổ sung của topping */
            additional_macronutrients?: components["schemas"]["MacroNutrients"] | null;
            /**
             * Is Selected
             * @description Trạng thái đã được VLM nhận diện hoặc người dùng chọn
             * @default false
             */
            is_selected?: boolean;
        };
        /**
         * VLMMealAnalysis
         * @description Structured response schema extracted directly from Vision-Language Model.
         *
         *     This represents the qualitative output of the VLM before passing into
         *     the deterministic nutrition resolver.
         * @example {
         *       "components": [
         *         {
         *           "estimated_gram": 200,
         *           "name": "cơm tấm"
         *         },
         *         {
         *           "estimated_gram": 120,
         *           "name": "sườn cốt lết nướng"
         *         },
         *         {
         *           "estimated_gram": 15,
         *           "name": "mỡ hành"
         *         },
         *         {
         *           "estimated_gram": 50,
         *           "name": "dưa leo cà chua"
         *         }
         *       ],
         *       "confidence": 0.95,
         *       "detected_portion": "standard",
         *       "dish_id": "com_tam_suon",
         *       "dish_name": "Cơm tấm sườn nướng",
         *       "dish_type": "dry_dish",
         *       "modifiers_detected": [
         *         "them_trung_op_la"
         *       ],
         *       "raw_explanation": "Đĩa sứ tròn góc chụp 45 độ, thấy rõ miếng sườn nướng than và 1 trứng ốp la lòng đào",
         *       "uncertainty_notes": "Sườn có lớp mỡ mỏng viền ngoài",
         *       "view_angle": "45_degree"
         *     }
         */
        VLMMealAnalysis: {
            /**
             * Dish Id
             * @description Mã định danh món ăn chuẩn snake_case khớp với CSDL nutrition_ref.json, ví dụ: 'com_tam_suon', 'pho_bo_tai'
             */
            dish_id: string;
            /**
             * Dish Name
             * @description Tên tiếng Việt hoàn chỉnh của món ăn (ví dụ: 'Cơm tấm sườn nướng', 'Phở bò tái')
             */
            dish_name: string;
            /** @description Phân loại tính chất món ăn để áp dụng dải dung sai calo (món khô ±12%, món nước ±20%) */
            dish_type: components["schemas"]["DishTypeEnum"];
            /**
             * @description Kích thước khẩu phần ước lượng từ ảnh 2D (small / standard / large)
             * @default standard
             */
            detected_portion?: components["schemas"]["PortionSizeEnum"];
            /**
             * @description Góc chụp ảnh (45_degree hoặc 90_degree)
             * @default 45_degree
             */
            view_angle?: components["schemas"]["ViewAngleEnum"] | null;
            /**
             * Confidence
             * @description Độ tự tin nhận diện món ăn từ mô hình AI (0.0 đến 1.0)
             */
            confidence: number;
            /**
             * Components
             * @description Danh sách các thành phần / nguyên liệu cấu thành món ăn nhìn thấy được
             */
            components?: components["schemas"]["DetectedComponent"][];
            /**
             * Modifiers Detected
             * @description Danh sách các topping / phụ gia nhận diện được (ví dụ: 'them_trung_op_la', 'them_cha_cua')
             */
            modifiers_detected?: string[];
            /**
             * Uncertainty Notes
             * @description Lưu ý nếu có thành phần bị che khuất hoặc ngập dưới nước dùng
             */
            uncertainty_notes?: string | null;
            /**
             * Raw Explanation
             * @description Cơ sở suy luận trực quan ngắn gọn của mô hình VLM
             */
            raw_explanation?: string | null;
        };
        /**
         * ViewAngleEnum
         * @description Camera view angle relative to the plate/bowl.
         * @enum {string}
         */
        ViewAngleEnum: "45_degree" | "90_degree" | "unknown";
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    scan_meal_api_v1_meals_scan_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "multipart/form-data": components["schemas"]["Body_scan_meal_api_v1_meals_scan_post"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ScanResponse"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiErrorResponse"];
                };
            };
            /** @description Request Entity Too Large */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiErrorResponse"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiErrorResponse"];
                };
            };
            /** @description Bad Gateway */
            502: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiErrorResponse"];
                };
            };
        };
    };
    reject_dish_api_v1_meals_scan__scan_id__reject_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                scan_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["RejectDishRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ScanResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiErrorResponse"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiErrorResponse"];
                };
            };
            /** @description Request Entity Too Large */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiErrorResponse"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiErrorResponse"];
                };
            };
            /** @description Bad Gateway */
            502: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiErrorResponse"];
                };
            };
        };
    };
    confirm_meal_api_v1_meals_confirm_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ConfirmMealRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ConfirmMealResponse"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiErrorResponse"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiErrorResponse"];
                };
            };
            /** @description Request Entity Too Large */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiErrorResponse"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiErrorResponse"];
                };
            };
        };
    };
    list_meals_api_v1_meals_get: {
        parameters: {
            query?: {
                date?: string | null;
                timezone?: string;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DailyMealLogResponse"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiErrorResponse"];
                };
            };
        };
    };
    daily_summary_api_v1_summary_daily_get: {
        parameters: {
            query?: {
                date?: string | null;
                timezone?: string;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DailySummaryResponse"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiErrorResponse"];
                };
            };
        };
    };
    catalogue_dishes_api_v1_catalogue_dishes_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["CatalogueDishSummary"][];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiErrorResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ApiErrorResponse"];
                };
            };
        };
    };
}
