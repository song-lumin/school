-- 纠纷证据图：全部改指向 uploads 中真实存在的文件（幂等，可重复执行）
UPDATE dispute SET evidence_images = '["/uploads/c2638b75-ad61-45c0-bb09-5a3463007b0a.jpg"]' WHERE id = 200;
UPDATE dispute SET evidence_images = '["/uploads/wallet.jpg"]'                                WHERE id = 201;
UPDATE dispute SET evidence_images = '["/uploads/72df7493-5afd-4446-8309-31d86844cc50.jpg"]'  WHERE id = 202;
UPDATE dispute SET evidence_images = '["/uploads/ae0b669c-c7cd-446b-acf6-a265dcef1264.jpg"]'  WHERE id = 203;
UPDATE dispute SET evidence_images = '["/uploads/bottle.jpg"]'                                WHERE id = 204;
UPDATE dispute SET evidence_images = '["/uploads/card.jpg"]'                                  WHERE id = 205;
UPDATE dispute SET evidence_images = '["/uploads/card.jpg"]'                                  WHERE id = 207;
UPDATE dispute SET evidence_images = '["/uploads/d0f2aeca-9683-43e5-82e6-fa65e2442fa9.jpg"]'  WHERE id = 208;
UPDATE dispute SET evidence_images = '["/uploads/backpack.jpg"]'                              WHERE id = 209;
UPDATE dispute SET evidence_images = '["/uploads/mug.jpg"]'                                   WHERE id = 210;
UPDATE dispute SET evidence_images = '["/uploads/cable.jpg"]'                                 WHERE id = 211;
UPDATE dispute SET evidence_images = '["/uploads/mug.jpg","/uploads/bottle.jpg"]'             WHERE id = 212;
UPDATE dispute SET evidence_images = '["/uploads/phone.jpg"]'                                 WHERE id = 213;
UPDATE dispute SET evidence_images = '["/uploads/bottle.jpg"]'                                WHERE id = 214;
UPDATE dispute SET evidence_images = '["/uploads/c2638b75-ad61-45c0-bb09-5a3463007b0a.jpg"]'  WHERE id = 215;
UPDATE dispute SET evidence_images = '["/uploads/wallet.jpg"]'                                WHERE id = 904;

SELECT id, evidence_images FROM dispute WHERE evidence_images IS NOT NULL AND evidence_images <> '' ORDER BY id;
