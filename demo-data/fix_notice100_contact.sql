UPDATE lost_notice
SET contact_info = '站内信联系，或到图书馆失物招领处登记'
WHERE id = 100;
SELECT id, title, contact_info FROM lost_notice WHERE id = 100;
