-- =============================================================================
-- setup.sql
-- CSC 310 Spring 2026 -- Door Entry System
-- =============================================================================
-- PURPOSE:
--   This file creates and seeds the entire relational database for the
--   keyless door entry system.  Run this file once to initialize the DB,
--   or re-run it any time you need a clean slate (all tables are dropped
--   and rebuilt from scratch).
-- =============================================================================

DROP TABLE IF EXISTS exceptions;
DROP TABLE IF EXISTS log;
DROP TABLE IF EXISTS permissions;
DROP TABLE IF EXISTS rooms;
DROP TABLE IF EXISTS people;
DROP TABLE IF EXISTS buildings;

-- =============================================================================
-- TABLE: buildings
-- =============================================================================
-- REQUIREMENT: "Buildings: name, location, status"
--
-- PURPOSE / USE CASE:
--   Stores every physical building in the system.  An administrator uses
--   this table to look up a building's current status before deciding
--   whether to grant access.  If status = 0 (locked down), NO entry is
--   permitted for ANY room in that building regardless of permissions.
-- =============================================================================

CREATE TABLE buildings (
    building_id   INTEGER PRIMARY KEY AUTOINCREMENT,  
    name          VARCHAR(100) NOT NULL,
    location      VARCHAR(200) NOT NULL,
    status        INTEGER NOT NULL DEFAULT 1          
                  CHECK (status IN (0, 1))             
);

CREATE INDEX idx_buildings_name ON buildings(name);


-- =============================================================================
-- TABLE: people
-- =============================================================================
-- REQUIREMENT: "People: person_id, name, role, authority_level, group"
--
-- PURPOSE / USE CASE:
--   Stores every person in the system -- students, faculty, staff, admins.
--   Used to verify who is swiping a card, what their role is, and whether
--   their authority_level is high enough to access a given room even without
--   an explicit permission record.
-- =============================================================================

CREATE TABLE people (
    person_id       INTEGER PRIMARY KEY,   
    name            VARCHAR(100) NOT NULL,
    role            VARCHAR(50)  NOT NULL, 
    authority_level INTEGER      NOT NULL DEFAULT 1,
                                           
    person_group    VARCHAR(50)            
);

CREATE INDEX idx_people_name ON people(name);


-- =============================================================================
-- TABLE: rooms
-- =============================================================================
-- REQUIREMENT: "Rooms: Building, Room_number, room_id, Purpose"
--
-- PURPOSE / USE CASE:
--   Stores every room in the system.  A door-swipe event identifies the
--   building and room being entered.  The purpose column describes what
--   the room is used for classroom, lab, office, server room, etc.
--   which an admin uses to set appropriate access policies.
-- =============================================================================

CREATE TABLE rooms (
    building_id   INTEGER      NOT NULL,               
    room_id       INTEGER      NOT NULL,               
    room_number   VARCHAR(20)  NOT NULL,               
    purpose       VARCHAR(100) NOT NULL DEFAULT 'general',

    PRIMARY KEY (building_id, room_id),
    FOREIGN KEY (building_id) REFERENCES buildings(building_id)
);

CREATE INDEX idx_rooms_building_room ON rooms(building_id, room_number);
-- =============================================================================
-- TABLE: permissions
-- =============================================================================
-- REQUIREMENT: "Permissions: building_id, room_id, person_id,
--               authority_level, start_time, end_time"
--
-- PURPOSE / USE CASE:
--   This is the access control list.  Each row says:
--     "Person P may enter room R in building B, between start_time and end_time."
--   If room_id = -1, the permission covers the ENTIRE building (all rooms).
--   The time fields use the format "dow,HH:MM" where dow is the day-of-week
--   number (0=Mon ... 6=Sun) or -1 meaning every day.
--   Example: '5,8:00' means Saturday at 8:00 AM.
-- =============================================================================

CREATE TABLE permissions (
    building_id     INTEGER      NOT NULL,
    room_id         INTEGER      NOT NULL,  
    person_id       INTEGER      NOT NULL,
    authority_level INTEGER      NOT NULL DEFAULT 1,
    start_time      VARCHAR(15)  NOT NULL,  
    end_time        VARCHAR(15)  NOT NULL, 

    
    PRIMARY KEY (building_id, room_id, person_id, start_time),

    FOREIGN KEY (building_id) REFERENCES buildings(building_id),
    FOREIGN KEY (person_id)   REFERENCES people(person_id)
    
);
-- =============================================================================
-- TABLE: log
-- =============================================================================
-- REQUIREMENT: "Log: person_id, room_id, enter_time"
--
-- NOTE FROM SPEC:
--   "If access is granted, then the door unlocks temporarily and a log entry
--    is made of the person, the room and the time of entry.
--    No logging is done when someone leaves."
-- PURPOSE / USE CASE:
--   Every successful door entry is recorded here.  Administrators query
--   this table for analytics: how many times was a room entered, when did
--   person P enter room R, etc.  We also store building_id so we can
--   answer building-level analytics without joining to rooms every time.
-- =============================================================================

CREATE TABLE log (
    person_id     INTEGER      NOT NULL,
    building_id   INTEGER      NOT NULL,
    room_id       INTEGER      NOT NULL,
    enter_time    DATETIME     NOT NULL,   -- format: 'YYYY-MM-DD HH:MM'

    PRIMARY KEY (person_id, building_id, room_id, enter_time),

    FOREIGN KEY (person_id)   REFERENCES people(person_id),
    FOREIGN KEY (building_id) REFERENCES buildings(building_id)
);

CREATE INDEX idx_log_room     ON log(building_id, room_id);
CREATE INDEX idx_log_person   ON log(person_id);
-- =============================================================================
-- TABLE: exceptions
-- =============================================================================
-- REQUIREMENT: "Exceptions: person_id, room_id, start_time, end_time"
--
-- PURPOSE / USE CASE:
--   Stores EXPLICIT DENIALS -- cases where a person is blocked from a room
--   even if they would otherwise have permission (e.g. a student under
--   academic suspension, a room under maintenance).
--   The canEnter() logic checks this table AFTER checking permissions:
--   if a matching exception exists for the person/room/time, access is denied.
-- =============================================================================

CREATE TABLE exceptions (
    person_id     INTEGER      NOT NULL,
    building_id   INTEGER      NOT NULL,
    room_id       INTEGER      NOT NULL,   
    start_time    VARCHAR(15)  NOT NULL,   
    end_time      VARCHAR(15)  NOT NULL,

    PRIMARY KEY (person_id, room_id, start_time),

    FOREIGN KEY (person_id)   REFERENCES people(person_id),
    FOREIGN KEY (building_id) REFERENCES buildings(building_id)
);
-- =============================================================================
-- SEED DATA: buildings
-- =============================================================================
-- Three campus buildings.  Status 1 = open, 0 = locked down.
-- Building IDs match the values used in permissions and log throughout
-- the existing Python code (17, 25, 42).

INSERT INTO buildings (building_id, name, location, status)
VALUES
    (17, 'Science Hall',      '100 Academic Drive',   1),
    (25, 'Engineering Tower', '200 Engineering Blvd', 1),
    (42, 'Library Annex',     '300 Campus Road',      0); 
-- =============================================================================
-- SEED DATA: people
-- =============================================================================
-- These person_ids match the values used throughout the existing Python code:
-- 1007, 99, 84, 66
-- Roles and authority levels are assigned to demonstrate the query
-- "who has the highest authority level" (analytics query #6).

INSERT INTO people (person_id, name, role, authority_level, person_group)
VALUES
    (1007, 'Alice Admin',   'admin',   5, 'administration'),
    (99,   'Bob Faculty',   'faculty', 4, 'engineering'),
    (84,   'Carol Staff',   'staff',   3, 'facilities'),
    (66,   'Dave Student',  'student', 1, 'biology');


-- =============================================================================
-- SEED DATA: rooms
-- =============================================================================
-- Rooms matching the (building, room_number) pairs used in the Python code:
-- (17,1028), (17,102), (17,101), (25,333), (25,100), (25,101),
-- (25,206), (25,400), (42,100), (42,101), (42,210)

INSERT INTO rooms (building_id, room_id, room_number, purpose) VALUES
    (17, 1028, '1028', 'lab'),
    (17,  102, '102',  'classroom'),
    (17,  101, '101',  'office'),
    (25,  333, '333',  'conference room'),
    (25,  100, '100',  'classroom'),
    (25,  101, '101',  'classroom'),
    (25,  206, '206',  'faculty office'),
    (25,  400, '400',  'server room'),
    (42,  100, '100',  'reading room'),
    (42,  101, '101',  'study hall'),
    (42,  210, '210',  'archive');


-- =============================================================================
-- SEED DATA: permissions
-- =============================================================================
-- Time format:  "dow,HH:MM"
--   dow = 0 (Mon) through 6 (Sun), or -1 = every day
-- room_id = -1 means permission covers entire building
--
-- These exactly preserve the original setup.sql data, but now with the
-- authority_level column included per the spec requirement.

INSERT INTO permissions (building_id, room_id, person_id, authority_level, start_time, end_time) VALUES
    
    (17, 1028, 1007, 5, '5,8:00',  '5,17:00'),
    (17,  102, 1007, 5, '-1,8:00', '-1,17:00'),
    (25,  333,   99, 4, '5,8:00',  '5,17:00'),
    (25,   -1, 1007, 5, '-1,8:00', '-1,17:00'),
    (25,   -1,   66, 1, '-1,8:00', '-1,17:00'),
    (17,  101,   66, 1, '0,8:00',  '0,17:00'),
    (17,  101,   66, 1, '1,8:00',  '1,17:00'),
    (17,  101,   66, 1, '2,8:00',  '2,17:00'),
    (17,  101,   66, 1, '3,8:00',  '3,17:00'),
    (17,  101,   66, 1, '4,8:00',  '4,17:00'),
    (17,  101,   66, 1, '5,8:00',  '5,17:00'),
    (17, 1028,   84, 3, '4,8:00',  '4,17:00'),
    (17,  101,   84, 3, '-1,8:00', '-1,17:00');


-- =============================================================================
-- SEED DATA: exceptions
-- =============================================================================
-- Dave (66) is blocked from building 42 entirely (it's the locked-down library)
-- on weekdays during exam week simulation.

INSERT INTO exceptions (person_id, building_id, room_id, start_time, end_time) VALUES
    (66, 42, -1, '-1,0:00', '-1,23:59');


-- =============================================================================
-- SEED DATA: log
-- =============================================================================
-- A small set of successful entries for analytics demonstrations.

INSERT INTO log (person_id, building_id, room_id, enter_time) VALUES
    (1007, 17, 1028, '2026-04-04 09:15'),
    (1007, 17, 1028, '2026-04-04 10:35'),
    (1007, 17,  102, '2026-04-06 08:30'),
    (99,   25,  333, '2026-04-04 11:00'),
    (99,   25,  333, '2026-04-04 16:45'),
    (1007, 25,  400, '2026-04-07 09:20'),
    (66,   25,  100, '2026-04-07 13:10'),
    (66,   17,  101, '2026-04-06 12:05'),
    (84,   17, 1028, '2026-04-03 14:25'),
    (84,   17,  101, '2026-04-08 10:10');


-- =============================================================================
-- VERIFICATION QUERIES 
-- =============================================================================

-- SELECT * FROM buildings;
-- SELECT * FROM people;
-- SELECT * FROM rooms;
-- SELECT * FROM permissions;
-- SELECT * FROM log;
-- SELECT * FROM exceptions;
