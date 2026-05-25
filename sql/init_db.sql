-- Database: db_fruit_recognition (MySQL 8)
CREATE DATABASE db_fruit_recognition
DEFAULT CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE db_fruit_recognition;

-- 用户表：密码使用 Werkzeug 生成的 password_hash 保存
CREATE TABLE `user` (
  `id` int NOT NULL AUTO_INCREMENT,
  `username` varchar(64) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `role` varchar(20) DEFAULT 'user',
  `phone` varchar(20) DEFAULT NULL,
  `email` varchar(128) DEFAULT NULL,
  `is_active` tinyint(1) DEFAULT 1,
  `province` varchar(64) DEFAULT NULL,
  `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`),
  KEY `ix_user_username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 水果类型表
CREATE TABLE `fruit_type` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(64) NOT NULL,
  `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 水果表
CREATE TABLE `fruit` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(128) NOT NULL,
  `type_id` int DEFAULT NULL,
  `origin` varchar(128) DEFAULT NULL,
  `price` decimal(10,2) DEFAULT 0.00,
  `stock` int DEFAULT 0,
  `image_path` varchar(256) DEFAULT NULL,
  `description` text,
  `status` varchar(20) DEFAULT 'on_sale',
  `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `type_id` (`type_id`),
  KEY `ix_fruit_name` (`name`),
  KEY `ix_fruit_origin` (`origin`),
  KEY `ix_fruit_status` (`status`),
  CONSTRAINT `fruit_type_id_fk`
    FOREIGN KEY (`type_id`) REFERENCES `fruit_type` (`id`)
    ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 订单表
CREATE TABLE `order` (
  `id` int NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `total_amount` decimal(12,2) DEFAULT 0.00,
  `status` varchar(20) DEFAULT 'pending',
  `province` varchar(64) DEFAULT NULL,
  `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `user_id` (`user_id`),
  KEY `ix_order_created_at` (`created_at`),
  KEY `ix_order_status` (`status`),
  CONSTRAINT `order_user_id_fk`
    FOREIGN KEY (`user_id`) REFERENCES `user` (`id`)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 订单明细表
CREATE TABLE `order_item` (
  `id` int NOT NULL AUTO_INCREMENT,
  `order_id` int NOT NULL,
  `fruit_id` int NOT NULL,
  `quantity` int DEFAULT 1,
  `price` decimal(10,2) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `order_id` (`order_id`),
  KEY `fruit_id` (`fruit_id`),
  CONSTRAINT `order_item_order_id_fk`
    FOREIGN KEY (`order_id`) REFERENCES `order` (`id`)
    ON DELETE CASCADE,
  CONSTRAINT `order_item_fruit_id_fk`
    FOREIGN KEY (`fruit_id`) REFERENCES `fruit` (`id`)
    ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 识别记录表
CREATE TABLE `recognition_record` (
  `id` int NOT NULL AUTO_INCREMENT,
  `user_id` int DEFAULT NULL,
  `image_path` varchar(256) DEFAULT NULL,
  `annotated_image_path` varchar(256) DEFAULT NULL,
  `result_class` varchar(128) DEFAULT NULL,
  `confidence` float DEFAULT NULL,
  `bbox_json` text,
  `source` varchar(20) DEFAULT 'single',
  `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `user_id` (`user_id`),
  KEY `ix_recognition_created_at` (`created_at`),
  CONSTRAINT `recognition_user_id_fk`
    FOREIGN KEY (`user_id`) REFERENCES `user` (`id`)
    ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- ========== 测试数据 ==========
-- 初始密码均为 123456，对应 password_hash 字段为 Werkzeug 生成的带盐哈希

INSERT INTO `user` (`username`, `password_hash`, `role`, `phone`, `email`, `province`) VALUES
('admin', 'scrypt:32768:8:1$RnHnJVEIBknWjEQP$f75f862a8a213924fa14ebdba4ef28a91851efa1810921819e6337c91beb8199c3a6c32799e5ab614940bc7ffd745d7c8e58bdd6a281a7cbfd51e90ae7d591e4', 'admin', '13800000001', 'admin@example.com', '北京市'),
('user1', 'scrypt:32768:8:1$RnHnJVEIBknWjEQP$f75f862a8a213924fa14ebdba4ef28a91851efa1810921819e6337c91beb8199c3a6c32799e5ab614940bc7ffd745d7c8e58bdd6a281a7cbfd51e90ae7d591e4', 'user', '13800000002', 'user1@example.com', '广东省');

INSERT INTO `fruit_type` (`name`) VALUES
('仁果类'),
('热带水果'),
('柑橘类'),
('浆果类');

-- 尽量和论文、模型8类保持一致
INSERT INTO `fruit` (`name`, `type_id`, `origin`, `price`, `stock`, `description`, `status`) VALUES
('苹果', 1, '山东', 8.50, 100, '红富士苹果', 'on_sale'),
('香蕉', 2, '海南', 5.00, 80, '新鲜香蕉', 'on_sale'),
('火龙果', 2, '广西', 9.90, 70, '红心火龙果', 'on_sale'),
('番石榴', 2, '福建', 7.80, 60, '新鲜番石榴', 'on_sale'),
('橙子', 3, '江西', 6.00, 90, '赣南脐橙', 'on_sale'),
('梨', 1, '河北', 6.50, 85, '雪花梨', 'on_sale'),
('菠萝', 2, '海南', 10.00, 50, '海南菠萝', 'on_sale'),
('释迦果', 2, '台湾', 18.00, 40, '新鲜释迦果', 'on_sale');

-- 订单测试数据
INSERT INTO `order` (`user_id`, `total_amount`, `status`, `province`, `created_at`) VALUES
(2, 22.00, 'completed', '广东省', DATE_SUB(CURRENT_TIMESTAMP, INTERVAL 1 DAY)),
(2, 18.00, 'completed', '广东省', DATE_SUB(CURRENT_TIMESTAMP, INTERVAL 2 DAY)),
(2, 42.00, 'completed', '广东省', DATE_SUB(CURRENT_TIMESTAMP, INTERVAL 3 DAY)),
(2, 15.00, 'completed', '广东省', DATE_SUB(CURRENT_TIMESTAMP, INTERVAL 5 DAY));

INSERT INTO `order_item` (`order_id`, `fruit_id`, `quantity`, `price`) VALUES
(1, 1, 2, 8.50),
(1, 2, 1, 5.00),
(2, 5, 3, 6.00),
(3, 7, 2, 10.00),
(3, 3, 2, 9.90),
(4, 6, 1, 6.50),
(4, 2, 1, 5.00);

-- 识别记录测试数据
INSERT INTO `recognition_record`
(`user_id`, `image_path`, `annotated_image_path`, `result_class`, `confidence`, `bbox_json`, `source`)
VALUES
(2, 'recognition/apple_test.jpg', 'recognition/annotated_apple_test.jpg', '苹果', 0.963,
 '[{"class_name":"苹果","confidence":0.963,"bbox":[50,60,260,280]}]', 'single'),
(2, 'recognition/banana_test.jpg', 'recognition/annotated_banana_test.jpg', '香蕉', 0.952,
 '[{"class_name":"香蕉","confidence":0.952,"bbox":[40,70,300,230]}]', 'single'),
(2, 'recognition/pitaya_test.jpg', 'recognition/annotated_pitaya_test.jpg', '火龙果', 0.918,
 '[{"class_name":"火龙果","confidence":0.918,"bbox":[80,90,310,330]}]', 'batch');