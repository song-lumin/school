UPDATE lost_notice SET images = '["/uploads/c2638b75-ad61-45c0-bb09-5a3463007b0a.jpg"]' WHERE id = 1;
UPDATE lost_notice SET images = '["/uploads/card.jpg"]' WHERE id = 2;
UPDATE lost_notice SET images = '["/uploads/d0f2aeca-9683-43e5-82e6-fa65e2442fa9.jpg"]' WHERE id = 3;
UPDATE lost_notice SET images = '["/uploads/mug.jpg"]' WHERE id = 4;
UPDATE lost_notice SET images = '["/uploads/ae0b669c-c7cd-446b-acf6-a265dcef1264.jpg"]' WHERE id = 5;
UPDATE lost_notice SET images = '["/uploads/backpack.jpg"]' WHERE id = 6;
SELECT id, title, images FROM lost_notice ORDER BY id;
