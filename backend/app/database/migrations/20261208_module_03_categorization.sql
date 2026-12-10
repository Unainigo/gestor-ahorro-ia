-- Run once against an existing PostgreSQL database before deploying this version.
-- Fresh databases receive the same shape through Base.metadata.create_all().

BEGIN;

ALTER TABLE categories
    ADD COLUMN IF NOT EXISTS ine_code VARCHAR(20),
    ADD COLUMN IF NOT EXISTS ine_name VARCHAR(200);

ALTER TABLE transaction_classifications
    DROP CONSTRAINT IF EXISTS ck_confidence_score;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = 'transaction_classifications'
          AND column_name = 'confidence_score'
          AND numeric_scale = 4
    ) THEN
        ALTER TABLE transaction_classifications
            ALTER COLUMN confidence_score TYPE NUMERIC(5, 2)
            USING confidence_score * 100;
    END IF;
END
$$;

ALTER TABLE transaction_classifications
    ALTER COLUMN confidence_score DROP NOT NULL,
    ALTER COLUMN model_id DROP NOT NULL,
    ADD COLUMN IF NOT EXISTS classification_source VARCHAR(30)
        NOT NULL DEFAULT 'ML_MODEL',
    ADD COLUMN IF NOT EXISTS review_status VARCHAR(30)
        NOT NULL DEFAULT 'NOT_REQUIRED',
    ADD COLUMN IF NOT EXISTS corrected_by_user_id UUID,
    ADD COLUMN IF NOT EXISTS correction_reason TEXT,
    ADD COLUMN IF NOT EXISTS previous_classification_id UUID;

UPDATE transaction_classifications
SET review_status = 'PENDING_REVIEW'
WHERE confidence_score < 80;

ALTER TABLE transaction_classifications
    ALTER COLUMN classification_source DROP DEFAULT,
    ALTER COLUMN review_status DROP DEFAULT,
    ADD CONSTRAINT ck_confidence_score
        CHECK (
            confidence_score IS NULL
            OR (confidence_score >= 0 AND confidence_score <= 100)
        ),
    ADD CONSTRAINT ck_classification_source
        CHECK (
            classification_source IN
            ('RULE_ENGINE', 'ML_MODEL', 'USER_CORRECTION')
        ),
    ADD CONSTRAINT ck_classification_review_status
        CHECK (
            review_status IN
            ('PENDING_REVIEW', 'NOT_REQUIRED', 'REVIEWED')
        );

ALTER TABLE transaction_classifications
    DROP CONSTRAINT IF EXISTS transaction_classifications_model_id_fkey,
    ADD CONSTRAINT transaction_classifications_model_id_fkey
        FOREIGN KEY (model_id) REFERENCES ml_models(id) ON DELETE SET NULL,
    DROP CONSTRAINT IF EXISTS transaction_classifications_predicted_category_id_fkey,
    ADD CONSTRAINT transaction_classifications_predicted_category_id_fkey
        FOREIGN KEY (predicted_category_id)
        REFERENCES categories(id) ON DELETE RESTRICT,
    ADD CONSTRAINT transaction_classifications_corrected_by_user_id_fkey
        FOREIGN KEY (corrected_by_user_id)
        REFERENCES users(id) ON DELETE SET NULL,
    ADD CONSTRAINT transaction_classifications_previous_classification_id_fkey
        FOREIGN KEY (previous_classification_id)
        REFERENCES transaction_classifications(id) ON DELETE SET NULL;

CREATE INDEX IF NOT EXISTS ix_classification_review_status
    ON transaction_classifications(review_status);

COMMIT;
