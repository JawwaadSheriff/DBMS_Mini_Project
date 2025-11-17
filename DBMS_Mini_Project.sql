-- ============================================================
--        RAILWAY MANAGEMENT SYSTEM – FULL SQL SCRIPT
-- ============================================================

DROP DATABASE IF EXISTS railway;
CREATE DATABASE railway;
USE railway;

-- ============================================================
--                        TABLES
-- ============================================================

-- 1. TRAIN MASTER
CREATE TABLE train_master (
    TRAIN_NO INT PRIMARY KEY,
    TRAIN_NAME VARCHAR(55),
    SOURCE_STATION VARCHAR(45),
    DEPARTURE_STATION VARCHAR(45),
    tickets_available INT,
    FARE_3AC INT,
    FARE_2AC INT,
    FARE_1AC INT
);

-- 2. HOTEL MASTER
CREATE TABLE hotel_master (
    SNo VARCHAR(10),
    Hotel_name VARCHAR(50),
    Manager_Name VARCHAR(45),
    Contact_No VARCHAR(45)
);

-- 3. TAXI MASTER
CREATE TABLE taxi_master (
    Driver_name VARCHAR(20),
    Vehicle_no VARCHAR(45),
    Driver_no VARCHAR(45)
);

-- 4. TICKET MASTER
CREATE TABLE ticket_master (
    pnr INT PRIMARY KEY,
    phone_number CHAR(10),
    train_no INT,
    class VARCHAR(10),
    date_booking DATE,
    date_journey DATE,
    booking_time TIME,
    amount VARCHAR(15),
    email VARCHAR(50),
    ticket_status VARCHAR(20),
    reservation_status CHAR(1),
    FOREIGN KEY (train_no) REFERENCES train_master(TRAIN_NO)
);

-- 5. TICKET DETAILS
CREATE TABLE ticket_details (
    pnr INT,
    pass_no INT,
    passenger_name VARCHAR(43),
    age INT,
    gender VARCHAR(15),
    ticket_status VARCHAR(20),
    reservation_status CHAR(1),
    PRIMARY KEY (pnr, pass_no),
    FOREIGN KEY (pnr) REFERENCES ticket_master(pnr)
);

-- ============================================================
--                     INSERT SAMPLE DATA
-- ============================================================

INSERT INTO train_master VALUES
(11011,'NZM DURONTO','Pune','Delhi',350,1000,1500,2000),
(11012,'TRAIN_2','Pune','Bangalore',350,500,1000,1500),
(11013,'TRAIN_3','Pune','Mumbai',350,200,350,500);

INSERT INTO hotel_master VALUES
('1','Hotel Taj Royale','Aryan Kapoor','9876543210'),
('2','Grand Spice Hotel','Preeti Sharma','8765432109');

INSERT INTO taxi_master VALUES
('Rahul Sharma','MH-01-AB-1234','789012345'),
('Priya Kapoor','DL-02-CD-5678','678901234');

-- ============================================================
--     FUNCTION: CHECK TICKET STATUS BASED ON JOURNEY DATE
-- ============================================================

DELIMITER //
CREATE FUNCTION check_ticket_status(journey DATE)
RETURNS VARCHAR(20)
DETERMINISTIC
BEGIN
    DECLARE result VARCHAR(20);
    IF journey < CURDATE() THEN
        SET result = 'EXPIRED';
    ELSE 
        SET result = 'BOOKED';
    END IF;
    RETURN result;
END //
DELIMITER ;

-- ============================================================
--               PROCEDURE: GET NEXT PNR NUMBER
-- ============================================================

DELIMITER //
CREATE PROCEDURE GetNextPNR(OUT nextpnr INT)
BEGIN
    SELECT IFNULL(MAX(pnr), 10000000) + 1 INTO nextpnr FROM ticket_master;
END //
DELIMITER ;

-- ============================================================
--                   TRIGGER 1: AUTO STATUS
-- ============================================================

DELIMITER //
CREATE TRIGGER set_ticket_status_before_insert
BEFORE INSERT ON ticket_master
FOR EACH ROW
BEGIN
    SET NEW.ticket_status = check_ticket_status(NEW.date_booking);
END //
DELIMITER ;

-- ============================================================
--                  TRIGGER 2: DEFAULT STATUS
-- ============================================================

DELIMITER //
CREATE TRIGGER set_default_status
BEFORE INSERT ON ticket_master
FOR EACH ROW
BEGIN
    IF NEW.ticket_status IS NULL THEN
        SET NEW.ticket_status = 'BOOKED';
    END IF;
END //
DELIMITER ;

-- ============================================================
--       ✅ TRIGGER 3: UPDATE ticket_details WHEN ticket_master UPDATES
-- ============================================================

DELIMITER //
CREATE TRIGGER update_ticket_details_after_update
AFTER UPDATE ON ticket_master
FOR EACH ROW
BEGIN
    UPDATE ticket_details
    SET ticket_status = NEW.ticket_status
    WHERE pnr = NEW.pnr;
END //
DELIMITER ;

-- ============================================================
--         COMPLEX QUERY EXAMPLES (Deliverable Requirement)
-- ============================================================

-- 1. MOST TRAVELLED DESTINATION
SELECT departure_station, COUNT(*) AS total_travelled
FROM ticket_master
JOIN train_master ON ticket_master.train_no = train_master.TRAIN_NO
GROUP BY departure_station
ORDER BY total_travelled DESC;

-- 2. PASSENGER + TRAIN JOIN
SELECT td.passenger_name, tm.TRAIN_NAME, tm.SOURCE_STATION, tm.DEPARTURE_STATION
FROM ticket_details td
JOIN ticket_master tkm ON td.pnr = tkm.pnr
JOIN train_master tm ON tkm.train_no = tm.TRAIN_NO;

-- 3. NESTED QUERY (Passengers older than average age)
SELECT passenger_name, age FROM ticket_details
WHERE age > (SELECT AVG(age) FROM ticket_details);

-- 4. SHOW TICKETS FOR A SPECIFIC TRAIN
SELECT * FROM ticket_master
WHERE train_no = 11011;

-- 5. DELETE INVALID TICKETS (train_no not in train_master)
DELETE FROM ticket_master
WHERE train_no NOT IN (SELECT TRAIN_NO FROM train_master);
