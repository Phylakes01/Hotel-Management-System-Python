-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1
-- Generation Time: Jan 17, 2026 at 02:43 AM
-- Server version: 10.4.32-MariaDB
-- PHP Version: 8.2.12

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Database: `hotel_db`
--

DELIMITER $$
--
-- Procedures
--
CREATE DEFINER=`root`@`localhost` PROCEDURE `CancelExpiredReservations` ()   BEGIN
    DECLARE v_count INT DEFAULT 0;
    DECLARE v_manila_time DATETIME;
    
    -- Get Manila time (UTC+8)
    SET v_manila_time = UTC_TIMESTAMP() + INTERVAL 8 HOUR;
    
    -- Create temporary table for expired reservations
    CREATE TEMPORARY TABLE IF NOT EXISTS expired_reservations AS
    SELECT b.id, b.room_id, b.customer_name, b.expected_checkin
    FROM bookings b
    WHERE b.status = 'Reserved' 
      AND b.expected_checkin < DATE(v_manila_time);
    
    -- Count expired reservations
    SELECT COUNT(*) INTO v_count FROM expired_reservations;
    
    IF v_count > 0 THEN
        -- Insert into history
        INSERT INTO history (
            room_id, customer_name, checkin_date, checkout_date,
            checkout_timestamp, price, days_stayed, price_per_day, status
        )
        SELECT 
            er.room_id, 
            er.customer_name, 
            er.expected_checkin, 
            DATE(v_manila_time),
            v_manila_time,
            0, 0, 0, 'Cancelled (Auto)'
        FROM expired_reservations er;
        
        -- Update room status
        UPDATE rooms r
        JOIN expired_reservations er ON r.room_id = er.room_id
        SET r.status = 'Available';
        
        -- Delete expired bookings
        DELETE b FROM bookings b
        JOIN expired_reservations er ON b.id = er.id;
        
        -- Drop temporary table
        DROP TEMPORARY TABLE IF EXISTS expired_reservations;
        
        SELECT CONCAT('Cancelled ', v_count, ' expired reservation(s)') as message;
    ELSE
        SELECT 'No expired reservations found' as message;
    END IF;
END$$

CREATE DEFINER=`root`@`localhost` PROCEDURE `CheckInReservation` (IN `p_booking_id` INT)   BEGIN
    DECLARE v_room_id VARCHAR(10);
    DECLARE v_manila_time DATETIME;
    
    -- Get Manila time (UTC+8)
    SET v_manila_time = UTC_TIMESTAMP() + INTERVAL 8 HOUR;
    
    -- Get room_id
    SELECT room_id INTO v_room_id FROM bookings WHERE id = p_booking_id;
    
    -- Update booking to active with timestamp
    UPDATE bookings 
    SET status = 'Active', 
        checkin_date = DATE(v_manila_time),
        checkin_timestamp = v_manila_time
    WHERE id = p_booking_id;
    
    -- Update room status
    UPDATE rooms SET status = 'Occupied' WHERE room_id = v_room_id;
    
    SELECT CONCAT('Check-in successful at ', v_manila_time) as message;
END$$

CREATE DEFINER=`root`@`localhost` PROCEDURE `CheckOutGuest` (IN `p_booking_id` INT, IN `p_checkout_timestamp` DATETIME)   BEGIN
    DECLARE v_room_id VARCHAR(10);
    DECLARE v_customer_name VARCHAR(100);
    DECLARE v_checkin_date DATE;
    DECLARE v_checkin_timestamp DATETIME;
    DECLARE v_price_per_day DECIMAL(10,2);
    DECLARE v_days_stayed INT;
    DECLARE v_total_price DECIMAL(10,2);
    
    -- Get booking details
    SELECT room_id, customer_name, checkin_date, checkin_timestamp
    INTO v_room_id, v_customer_name, v_checkin_date, v_checkin_timestamp
    FROM bookings WHERE id = p_booking_id;
    
    -- Get room price
    SELECT price INTO v_price_per_day FROM rooms WHERE room_id = v_room_id;
    
    -- Calculate days stayed based on timestamps
    IF v_checkin_timestamp IS NOT NULL THEN
        -- Calculate based on actual timestamps
        SET v_days_stayed = CEIL(TIMESTAMPDIFF(HOUR, v_checkin_timestamp, p_checkout_timestamp) / 24);
    ELSE
        -- Fallback to date-based calculation
        SET v_days_stayed = DATEDIFF(DATE(p_checkout_timestamp), v_checkin_date);
    END IF;
    
    -- Ensure minimum 1 day
    IF v_days_stayed < 1 THEN
        SET v_days_stayed = 1;
    END IF;
    
    -- Calculate total price
    SET v_total_price = v_price_per_day * v_days_stayed;
    
    -- Insert into history
    INSERT INTO history (
        room_id, customer_name, checkin_date, checkout_date,
        checkin_timestamp, checkout_timestamp,
        price, days_stayed, price_per_day, status
    ) VALUES (
        v_room_id, v_customer_name, v_checkin_date, DATE(p_checkout_timestamp),
        v_checkin_timestamp, p_checkout_timestamp,
        v_total_price, v_days_stayed, v_price_per_day, 'Completed'
    );
    
    -- Delete booking and update room status
    DELETE FROM bookings WHERE id = p_booking_id;
    UPDATE rooms SET status = 'Available' WHERE room_id = v_room_id;
    
    -- Return calculated values
    SELECT v_total_price as total_price, v_days_stayed as days_stayed, v_price_per_day as price_per_day;
END$$

CREATE DEFINER=`root`@`localhost` PROCEDURE `GetDailyReport` (IN `p_date` DATE)   BEGIN
    -- Occupied rooms
    SELECT 'Occupied Rooms' as category, COUNT(*) as value
    FROM bookings b
    JOIN rooms r ON b.room_id = r.room_id
    WHERE b.status = 'Active' 
      AND DATE(b.checkin_date) <= p_date
      AND (b.checkout_timestamp IS NULL OR DATE(b.checkout_timestamp) > p_date);
    
    -- Check-ins for the day
    SELECT 'Today\'s Check-ins' as category, COUNT(*) as value
    FROM bookings
    WHERE status = 'Active' AND DATE(checkin_date) = p_date;
    
    -- Check-outs for the day
    SELECT 'Today\'s Check-outs' as category, COUNT(*) as value
    FROM history
    WHERE status = 'Completed' AND DATE(checkout_date) = p_date;
    
    -- Today's revenue
    SELECT 'Today\'s Revenue' as category, CONCAT('₱', FORMAT(COALESCE(SUM(price), 0), 2)) as value
    FROM history
    WHERE status = 'Completed' AND DATE(checkout_date) = p_date;
    
    -- Available rooms
    SELECT 'Available Rooms' as category, COUNT(*) as value
    FROM rooms
    WHERE status = 'Available';
END$$

DELIMITER ;

-- --------------------------------------------------------

--
-- Table structure for table `bookings`
--

CREATE TABLE `bookings` (
  `id` int(11) NOT NULL,
  `room_id` varchar(10) DEFAULT NULL,
  `customer_name` varchar(100) DEFAULT NULL,
  `checkin_date` date DEFAULT NULL,
  `checkin_timestamp` datetime DEFAULT NULL,
  `expected_checkin` date DEFAULT NULL,
  `checkout_timestamp` datetime DEFAULT NULL,
  `status` varchar(20) DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  `price` decimal(10,2) DEFAULT 0.00,
  `days_stayed` int(11) DEFAULT 1
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data for table `bookings`
--

INSERT INTO `bookings` (`id`, `room_id`, `customer_name`, `checkin_date`, `checkin_timestamp`, `expected_checkin`, `checkout_timestamp`, `status`, `created_at`, `price`, `days_stayed`) VALUES
(26, '104', 'Myre Andy', '2026-01-17', '2026-01-17 08:53:56', NULL, NULL, 'Active', '2026-01-17 00:53:56', 2500.00, 1);

--
-- Triggers `bookings`
--
DELIMITER $$
CREATE TRIGGER `trg_booking_checkin_timestamp` BEFORE INSERT ON `bookings` FOR EACH ROW BEGIN
    IF NEW.checkin_timestamp IS NOT NULL AND NEW.checkin_date IS NULL THEN
        SET NEW.checkin_date = DATE(NEW.checkin_timestamp);
    END IF;
END
$$
DELIMITER ;
DELIMITER $$
CREATE TRIGGER `trg_booking_delete` AFTER DELETE ON `bookings` FOR EACH ROW BEGIN
    -- Check if there are other active bookings for this room
    IF NOT EXISTS (SELECT 1 FROM bookings WHERE room_id = OLD.room_id AND status IN ('Active', 'Reserved')) THEN
        UPDATE rooms SET status = 'Available' WHERE room_id = OLD.room_id;
    END IF;
END
$$
DELIMITER ;
DELIMITER $$
CREATE TRIGGER `trg_booking_insert` AFTER INSERT ON `bookings` FOR EACH ROW BEGIN
    IF NEW.status = 'Active' THEN
        UPDATE rooms SET status = 'Occupied' WHERE room_id = NEW.room_id;
    ELSEIF NEW.status = 'Reserved' THEN
        UPDATE rooms SET status = 'Reserved' WHERE room_id = NEW.room_id;
    END IF;
END
$$
DELIMITER ;

-- --------------------------------------------------------

--
-- Stand-in structure for view `customer_statistics`
-- (See below for the actual view)
--
CREATE TABLE `customer_statistics` (
`customer_name` varchar(100)
,`total_stays` bigint(21)
,`total_days` decimal(32,0)
,`total_spent` decimal(32,2)
,`avg_stay_length` decimal(14,4)
,`last_visit` date
);

-- --------------------------------------------------------

--
-- Stand-in structure for view `daily_occupancy`
-- (See below for the actual view)
--
CREATE TABLE `daily_occupancy` (
`date` date
,`total_checkins` bigint(21)
,`active_stays` decimal(22,0)
,`reservations` decimal(22,0)
);

-- --------------------------------------------------------

--
-- Table structure for table `history`
--

CREATE TABLE `history` (
  `id` int(11) NOT NULL,
  `room_id` varchar(10) DEFAULT NULL,
  `customer_name` varchar(100) DEFAULT NULL,
  `checkin_date` date DEFAULT NULL,
  `checkout_date` date DEFAULT NULL,
  `checkin_timestamp` datetime DEFAULT NULL,
  `checkout_timestamp` datetime DEFAULT NULL,
  `actual_hours_stayed` decimal(10,2) DEFAULT NULL,
  `price` decimal(10,2) DEFAULT NULL,
  `days_stayed` int(11) DEFAULT 1,
  `price_per_day` decimal(10,2) DEFAULT 0.00,
  `status` varchar(20) DEFAULT 'Completed'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data for table `history`
--

INSERT INTO `history` (`id`, `room_id`, `customer_name`, `checkin_date`, `checkout_date`, `checkin_timestamp`, `checkout_timestamp`, `actual_hours_stayed`, `price`, `days_stayed`, `price_per_day`, `status`) VALUES
(25, '101', 'Jaymarc', '2026-01-08', '2026-01-08', '2026-01-08 10:54:46', '2026-01-08 11:04:15', NULL, 1500.00, 1, 1500.00, 'Completed'),
(26, '104', 'James', '2026-01-08', '2026-01-08', '2026-01-08 11:14:25', '2026-01-08 11:14:29', NULL, 2500.00, 1, 2500.00, 'Completed'),
(27, '104', 'Myre', '2026-01-08', '2026-01-08', '2026-01-08 11:28:22', '2026-01-08 11:28:28', NULL, 2500.00, 1, 2500.00, 'Completed'),
(28, '201', 'Felix', '2026-01-08', '2026-01-08', '2026-01-08 11:53:55', '2026-01-08 11:54:01', NULL, 1500.00, 1, 1500.00, 'Completed'),
(29, '105', 'Janssen', '2026-01-08', '2026-01-08', '2026-01-08 12:32:17', '2026-01-08 12:32:23', NULL, 500.00, 1, 500.00, 'Completed'),
(30, '201', 'Jeremiah', '2026-01-08', '2026-01-08', '2026-01-08 12:37:01', '2026-01-08 12:46:23', NULL, 1500.00, 1, 1500.00, 'Completed'),
(31, '101', 'James', '2026-01-08', '2026-01-08', '2026-01-08 13:15:31', '2026-01-08 13:15:36', NULL, 1500.00, 1, 1500.00, 'Completed'),
(32, '101', 'Aaron Sean', '2026-01-08', '2026-01-08', '2026-01-08 13:30:06', '2026-01-08 13:30:10', NULL, 1500.00, 1, 1500.00, 'Completed'),
(33, '101', 'Jones', '2026-01-08', '2026-01-08', '2026-01-08 13:47:22', '2026-01-08 13:47:29', NULL, 1500.00, 1, 1500.00, 'Completed'),
(34, '101', 'Jay', '2026-01-08', '2026-01-15', '2026-01-08 15:06:12', '2026-01-15 07:08:31', NULL, 10500.00, 7, 1500.00, 'Completed');

--
-- Triggers `history`
--
DELIMITER $$
CREATE TRIGGER `trg_history_checkout_timestamp` BEFORE INSERT ON `history` FOR EACH ROW BEGIN
    IF NEW.checkout_timestamp IS NOT NULL AND NEW.checkout_date IS NULL THEN
        SET NEW.checkout_date = DATE(NEW.checkout_timestamp);
    END IF;
    
    -- Ensure days_stayed is at least 1
    IF NEW.days_stayed IS NULL OR NEW.days_stayed < 1 THEN
        SET NEW.days_stayed = 1;
    END IF;
END
$$
DELIMITER ;

-- --------------------------------------------------------

--
-- Stand-in structure for view `monthly_earnings`
-- (See below for the actual view)
--
CREATE TABLE `monthly_earnings` (
`year` int(4)
,`month` int(2)
,`total_bookings` bigint(21)
,`total_earnings` decimal(32,2)
,`avg_days_stayed` decimal(14,4)
,`avg_daily_rate` decimal(36,6)
);

-- --------------------------------------------------------

--
-- Table structure for table `receipts`
--

CREATE TABLE `receipts` (
  `id` int(11) NOT NULL,
  `booking_id` int(11) NOT NULL,
  `customer_name` varchar(100) NOT NULL,
  `room_id` varchar(10) NOT NULL,
  `days_stayed` int(11) DEFAULT 1,
  `subtotal` decimal(10,2) DEFAULT 0.00,
  `vat_amount` decimal(10,2) DEFAULT 0.00,
  `total_amount` decimal(10,2) DEFAULT 0.00,
  `checkout_date` datetime NOT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Table structure for table `rooms`
--

CREATE TABLE `rooms` (
  `room_id` varchar(10) NOT NULL,
  `type` varchar(50) DEFAULT NULL,
  `price` decimal(10,2) DEFAULT NULL,
  `status` varchar(20) DEFAULT 'Available'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data for table `rooms`
--

INSERT INTO `rooms` (`room_id`, `type`, `price`, `status`) VALUES
('101', 'Standard', 1500.00, 'Available'),
('102', 'Standard', 1500.00, 'Available'),
('103', 'Deluxe', 2500.00, 'Available'),
('104', 'Deluxe', 2500.00, 'Occupied'),
('105', 'Budget', 500.00, 'Available'),
('201', 'Standard', 1500.00, 'Available'),
('202', 'Standard', 1500.00, 'Available'),
('203', 'Deluxe', 2500.00, 'Available'),
('204', 'Deluxe', 2500.00, 'Available');

-- --------------------------------------------------------

--
-- Stand-in structure for view `room_revenue`
-- (See below for the actual view)
--
CREATE TABLE `room_revenue` (
`room_id` varchar(10)
,`type` varchar(50)
,`price` decimal(10,2)
,`total_bookings` bigint(21)
,`total_revenue` decimal(32,2)
,`avg_stay_duration` decimal(14,4)
);

-- --------------------------------------------------------

--
-- Table structure for table `users`
--

CREATE TABLE `users` (
  `id` int(11) NOT NULL,
  `username` varchar(50) NOT NULL,
  `password` varchar(100) NOT NULL,
  `role` varchar(20) DEFAULT 'staff',
  `full_name` varchar(100) DEFAULT '',
  `email` varchar(100) DEFAULT '',
  `phone` varchar(20) DEFAULT '',
  `address` text DEFAULT NULL,
  `notify_email` tinyint(1) DEFAULT 1,
  `notify_sms` tinyint(1) DEFAULT 0,
  `default_view` varchar(50) DEFAULT 'Front Desk',
  `created_at` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Dumping data for table `users`
--

INSERT INTO `users` (`id`, `username`, `password`, `role`, `full_name`, `email`, `phone`, `address`, `notify_email`, `notify_sms`, `default_view`, `created_at`) VALUES
(1, 'Jasper@24', 'Jasper@24', 'admin', 'Jasper Boticario', 'jasperboticario1124@gmail.com', '+639123456789', 'Manila, Philippines', 0, 0, 'Front Desk', '2026-01-06 08:58:40');

-- --------------------------------------------------------

--
-- Structure for view `customer_statistics`
--
DROP TABLE IF EXISTS `customer_statistics`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `customer_statistics`  AS SELECT `history`.`customer_name` AS `customer_name`, count(0) AS `total_stays`, sum(`history`.`days_stayed`) AS `total_days`, sum(`history`.`price`) AS `total_spent`, avg(`history`.`days_stayed`) AS `avg_stay_length`, max(`history`.`checkout_date`) AS `last_visit` FROM `history` WHERE `history`.`status` = 'Completed' GROUP BY `history`.`customer_name` HAVING count(0) >= 1 ORDER BY sum(`history`.`price`) DESC ;

-- --------------------------------------------------------

--
-- Structure for view `daily_occupancy`
--
DROP TABLE IF EXISTS `daily_occupancy`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `daily_occupancy`  AS SELECT cast(`bookings`.`checkin_timestamp` as date) AS `date`, count(0) AS `total_checkins`, sum(case when `bookings`.`status` = 'Active' then 1 else 0 end) AS `active_stays`, sum(case when `bookings`.`status` = 'Reserved' then 1 else 0 end) AS `reservations` FROM `bookings` GROUP BY cast(`bookings`.`checkin_timestamp` as date) ORDER BY cast(`bookings`.`checkin_timestamp` as date) DESC ;

-- --------------------------------------------------------

--
-- Structure for view `monthly_earnings`
--
DROP TABLE IF EXISTS `monthly_earnings`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `monthly_earnings`  AS SELECT year(`history`.`checkout_date`) AS `year`, month(`history`.`checkout_date`) AS `month`, count(0) AS `total_bookings`, sum(`history`.`price`) AS `total_earnings`, avg(`history`.`days_stayed`) AS `avg_days_stayed`, sum(`history`.`price`) / sum(`history`.`days_stayed`) AS `avg_daily_rate` FROM `history` WHERE `history`.`status` = 'Completed' GROUP BY year(`history`.`checkout_date`), month(`history`.`checkout_date`) ORDER BY year(`history`.`checkout_date`) DESC, month(`history`.`checkout_date`) DESC ;

-- --------------------------------------------------------

--
-- Structure for view `room_revenue`
--
DROP TABLE IF EXISTS `room_revenue`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `room_revenue`  AS SELECT `r`.`room_id` AS `room_id`, `r`.`type` AS `type`, `r`.`price` AS `price`, count(`h`.`id`) AS `total_bookings`, coalesce(sum(`h`.`price`),0) AS `total_revenue`, coalesce(avg(`h`.`days_stayed`),0) AS `avg_stay_duration` FROM (`rooms` `r` left join `history` `h` on(`r`.`room_id` = `h`.`room_id` and `h`.`status` = 'Completed')) GROUP BY `r`.`room_id`, `r`.`type`, `r`.`price` ORDER BY coalesce(sum(`h`.`price`),0) DESC ;

--
-- Indexes for dumped tables
--

--
-- Indexes for table `bookings`
--
ALTER TABLE `bookings`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_bookings_status` (`status`),
  ADD KEY `idx_bookings_room_id` (`room_id`),
  ADD KEY `idx_bookings_checkin_date` (`checkin_date`),
  ADD KEY `idx_bookings_expected_checkin` (`expected_checkin`),
  ADD KEY `idx_bookings_checkin_timestamp` (`checkin_timestamp`);

--
-- Indexes for table `history`
--
ALTER TABLE `history`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_history_status` (`status`),
  ADD KEY `idx_history_room_id` (`room_id`),
  ADD KEY `idx_history_checkin_date` (`checkin_date`),
  ADD KEY `idx_history_checkout_date` (`checkout_date`),
  ADD KEY `idx_history_checkin_timestamp` (`checkin_timestamp`),
  ADD KEY `idx_history_checkout_timestamp` (`checkout_timestamp`);

--
-- Indexes for table `receipts`
--
ALTER TABLE `receipts`
  ADD PRIMARY KEY (`id`),
  ADD KEY `booking_id` (`booking_id`),
  ADD KEY `room_id` (`room_id`);

--
-- Indexes for table `rooms`
--
ALTER TABLE `rooms`
  ADD PRIMARY KEY (`room_id`),
  ADD KEY `idx_rooms_status` (`status`),
  ADD KEY `idx_rooms_type` (`type`);

--
-- Indexes for table `users`
--
ALTER TABLE `users`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `username` (`username`),
  ADD UNIQUE KEY `email` (`email`),
  ADD UNIQUE KEY `email_2` (`email`),
  ADD KEY `idx_users_username` (`username`),
  ADD KEY `idx_users_email` (`email`),
  ADD KEY `idx_users_role` (`role`);

--
-- AUTO_INCREMENT for dumped tables
--

--
-- AUTO_INCREMENT for table `bookings`
--
ALTER TABLE `bookings`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=27;

--
-- AUTO_INCREMENT for table `history`
--
ALTER TABLE `history`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=35;

--
-- AUTO_INCREMENT for table `receipts`
--
ALTER TABLE `receipts`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=34;

--
-- AUTO_INCREMENT for table `users`
--
ALTER TABLE `users`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=4;

--
-- Constraints for dumped tables
--

--
-- Constraints for table `bookings`
--
ALTER TABLE `bookings`
  ADD CONSTRAINT `bookings_ibfk_1` FOREIGN KEY (`room_id`) REFERENCES `rooms` (`room_id`) ON DELETE CASCADE;

--
-- Constraints for table `receipts`
--
ALTER TABLE `receipts`
  ADD CONSTRAINT `receipts_ibfk_1` FOREIGN KEY (`booking_id`) REFERENCES `bookings` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `receipts_ibfk_2` FOREIGN KEY (`room_id`) REFERENCES `rooms` (`room_id`) ON DELETE CASCADE;
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
