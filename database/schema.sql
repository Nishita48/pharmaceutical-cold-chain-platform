-- public.medicines definition

-- Drop table

-- DROP TABLE public.medicines;

CREATE TABLE public.medicines (
	medicine_id int8 GENERATED ALWAYS AS IDENTITY( INCREMENT BY 1 MINVALUE 1 MAXVALUE 9223372036854775807 START 1 CACHE 1 NO CYCLE) NOT NULL,
	medicine_code varchar(50) NOT NULL,
	medicine_name varchar(150) NOT NULL,
	medicine_category varchar(100) NULL,
	min_temperature_c numeric(5, 2) NOT NULL,
	max_temperature_c numeric(5, 2) NOT NULL,
	created_at timestamp DEFAULT CURRENT_TIMESTAMP NULL,
	CONSTRAINT chk_medicine_temperature CHECK ((min_temperature_c < max_temperature_c)),
	CONSTRAINT medicines_max_temperature_c_not_null NOT NULL max_temperature_c,
	CONSTRAINT medicines_medicine_code_key UNIQUE (medicine_code),
	CONSTRAINT medicines_medicine_code_not_null NOT NULL medicine_code,
	CONSTRAINT medicines_medicine_id_not_null NOT NULL medicine_id,
	CONSTRAINT medicines_medicine_name_not_null NOT NULL medicine_name,
	CONSTRAINT medicines_min_temperature_c_not_null NOT NULL min_temperature_c,
	CONSTRAINT medicines_pkey PRIMARY KEY (medicine_id)
);


-- public.pipeline_logs definition

-- Drop table

-- DROP TABLE public.pipeline_logs;

CREATE TABLE public.pipeline_logs (
	log_id int8 GENERATED ALWAYS AS IDENTITY( INCREMENT BY 1 MINVALUE 1 MAXVALUE 9223372036854775807 START 1 CACHE 1 NO CYCLE) NOT NULL,
	dag_id varchar(150) NULL,
	task_id varchar(150) NULL,
	run_id varchar(150) NULL,
	execution_status varchar(30) NOT NULL,
	records_processed int4 DEFAULT 0 NULL,
	error_message text NULL,
	started_at timestamp NULL,
	completed_at timestamp NULL,
	created_at timestamp DEFAULT CURRENT_TIMESTAMP NULL,
	CONSTRAINT chk_execution_status CHECK (((execution_status)::text = ANY ((ARRAY['Running'::character varying, 'Success'::character varying, 'Failed'::character varying, 'Retrying'::character varying])::text[]))),
	CONSTRAINT chk_records_processed CHECK ((records_processed >= 0)),
	CONSTRAINT pipeline_logs_execution_status_not_null NOT NULL execution_status,
	CONSTRAINT pipeline_logs_log_id_not_null NOT NULL log_id,
	CONSTRAINT pipeline_logs_pkey PRIMARY KEY (log_id)
);


-- public.vehicles definition

-- Drop table

-- DROP TABLE public.vehicles;

CREATE TABLE public.vehicles (
	vehicle_id int8 GENERATED ALWAYS AS IDENTITY( INCREMENT BY 1 MINVALUE 1 MAXVALUE 9223372036854775807 START 1 CACHE 1 NO CYCLE) NOT NULL,
	vehicle_code varchar(50) NOT NULL,
	vehicle_type varchar(100) NULL,
	registration_number varchar(50) NULL,
	capacity_kg numeric(10, 2) NULL,
	created_at timestamp DEFAULT CURRENT_TIMESTAMP NULL,
	CONSTRAINT vehicles_pkey PRIMARY KEY (vehicle_id),
	CONSTRAINT vehicles_registration_number_key UNIQUE (registration_number),
	CONSTRAINT vehicles_vehicle_code_key UNIQUE (vehicle_code),
	CONSTRAINT vehicles_vehicle_code_not_null NOT NULL vehicle_code,
	CONSTRAINT vehicles_vehicle_id_not_null NOT NULL vehicle_id
);


-- public.sensors definition

-- Drop table

-- DROP TABLE public.sensors;

CREATE TABLE public.sensors (
	sensor_id int8 GENERATED ALWAYS AS IDENTITY( INCREMENT BY 1 MINVALUE 1 MAXVALUE 9223372036854775807 START 1 CACHE 1 NO CYCLE) NOT NULL,
	sensor_code varchar(50) NOT NULL,
	sensor_type varchar(50) NOT NULL,
	manufacturer varchar(100) NULL,
	vehicle_id int8 NULL,
	installation_date date NULL,
	sensor_status varchar(30) DEFAULT 'Active'::character varying NULL,
	CONSTRAINT sensors_pkey PRIMARY KEY (sensor_id),
	CONSTRAINT sensors_sensor_code_key UNIQUE (sensor_code),
	CONSTRAINT sensors_sensor_code_not_null NOT NULL sensor_code,
	CONSTRAINT sensors_sensor_id_not_null NOT NULL sensor_id,
	CONSTRAINT sensors_sensor_type_not_null NOT NULL sensor_type,
	CONSTRAINT fk_sensor_vehicle FOREIGN KEY (vehicle_id) REFERENCES public.vehicles(vehicle_id)
);


-- public.shipments definition

-- Drop table

-- DROP TABLE public.shipments;

CREATE TABLE public.shipments (
	shipment_id int8 GENERATED ALWAYS AS IDENTITY( INCREMENT BY 1 MINVALUE 1 MAXVALUE 9223372036854775807 START 1 CACHE 1 NO CYCLE) NOT NULL,
	shipment_code varchar(50) NOT NULL,
	medicine_id int8 NOT NULL,
	vehicle_id int8 NULL,
	origin varchar(150) NOT NULL,
	destination varchar(150) NOT NULL,
	dispatch_time timestamp NULL,
	expected_delivery_time timestamp NULL,
	actual_delivery_time timestamp NULL,
	shipment_status varchar(30) DEFAULT 'Created'::character varying NULL,
	created_at timestamp DEFAULT CURRENT_TIMESTAMP NULL,
	updated_at timestamp DEFAULT CURRENT_TIMESTAMP NULL,
	CONSTRAINT chk_delivery_time CHECK (((expected_delivery_time IS NULL) OR (dispatch_time IS NULL) OR (expected_delivery_time >= dispatch_time))),
	CONSTRAINT chk_shipment_status CHECK (((shipment_status)::text = ANY ((ARRAY['Created'::character varying, 'Dispatched'::character varying, 'In Transit'::character varying, 'Delivered'::character varying, 'Delayed'::character varying, 'Cancelled'::character varying])::text[]))),
	CONSTRAINT shipments_destination_not_null NOT NULL destination,
	CONSTRAINT shipments_medicine_id_not_null NOT NULL medicine_id,
	CONSTRAINT shipments_origin_not_null NOT NULL origin,
	CONSTRAINT shipments_pkey PRIMARY KEY (shipment_id),
	CONSTRAINT shipments_shipment_code_key UNIQUE (shipment_code),
	CONSTRAINT shipments_shipment_code_not_null NOT NULL shipment_code,
	CONSTRAINT shipments_shipment_id_not_null NOT NULL shipment_id,
	CONSTRAINT fk_shipment_medicine FOREIGN KEY (medicine_id) REFERENCES public.medicines(medicine_id),
	CONSTRAINT fk_shipment_vehicle FOREIGN KEY (vehicle_id) REFERENCES public.vehicles(vehicle_id)
);
CREATE INDEX idx_shipments_medicine ON public.shipments USING btree (medicine_id);
CREATE INDEX idx_shipments_status ON public.shipments USING btree (shipment_status);
CREATE INDEX idx_shipments_vehicle ON public.shipments USING btree (vehicle_id);


-- public.ml_predictions definition

-- Drop table

-- DROP TABLE public.ml_predictions;

CREATE TABLE public.ml_predictions (
	prediction_id int8 GENERATED ALWAYS AS IDENTITY( INCREMENT BY 1 MINVALUE 1 MAXVALUE 9223372036854775807 START 1 CACHE 1 NO CYCLE) NOT NULL,
	shipment_id int8 NOT NULL,
	prediction_type varchar(100) NOT NULL,
	predicted_breach bool NOT NULL,
	risk_score numeric(5, 2) NULL,
	predicted_temperature numeric(6, 2) NULL,
	model_name varchar(100) NULL,
	model_version varchar(50) NULL,
	prediction_time timestamp DEFAULT CURRENT_TIMESTAMP NULL,
	CONSTRAINT chk_risk_score CHECK (((risk_score >= (0)::numeric) AND (risk_score <= (100)::numeric))),
	CONSTRAINT ml_predictions_pkey PRIMARY KEY (prediction_id),
	CONSTRAINT ml_predictions_predicted_breach_not_null NOT NULL predicted_breach,
	CONSTRAINT ml_predictions_prediction_id_not_null NOT NULL prediction_id,
	CONSTRAINT ml_predictions_prediction_type_not_null NOT NULL prediction_type,
	CONSTRAINT ml_predictions_shipment_id_not_null NOT NULL shipment_id,
	CONSTRAINT fk_prediction_shipment FOREIGN KEY (shipment_id) REFERENCES public.shipments(shipment_id)
);
CREATE INDEX idx_predictions_shipment ON public.ml_predictions USING btree (shipment_id);


-- public.sensor_readings_raw definition

-- Drop table

-- DROP TABLE public.sensor_readings_raw;

CREATE TABLE public.sensor_readings_raw (
	raw_reading_id int8 GENERATED ALWAYS AS IDENTITY( INCREMENT BY 1 MINVALUE 1 MAXVALUE 9223372036854775807 START 1 CACHE 1 NO CYCLE) NOT NULL,
	shipment_id int8 NOT NULL,
	sensor_id int8 NULL,
	temperature_c numeric(6, 2) NULL,
	humidity_percent numeric(6, 2) NULL,
	latitude numeric(9, 6) NULL,
	longitude numeric(9, 6) NULL,
	recorded_at timestamp NULL,
	received_at timestamp DEFAULT CURRENT_TIMESTAMP NULL,
	raw_payload jsonb NULL,
	processing_status varchar(30) DEFAULT 'Pending'::character varying NULL,
	CONSTRAINT sensor_readings_raw_pkey PRIMARY KEY (raw_reading_id),
	CONSTRAINT sensor_readings_raw_raw_reading_id_not_null NOT NULL raw_reading_id,
	CONSTRAINT sensor_readings_raw_shipment_id_not_null NOT NULL shipment_id,
	CONSTRAINT fk_raw_sensor FOREIGN KEY (sensor_id) REFERENCES public.sensors(sensor_id),
	CONSTRAINT fk_raw_shipment FOREIGN KEY (shipment_id) REFERENCES public.shipments(shipment_id)
);
CREATE INDEX idx_raw_recorded_at ON public.sensor_readings_raw USING btree (recorded_at);
CREATE INDEX idx_raw_shipment ON public.sensor_readings_raw USING btree (shipment_id);


-- public.shipment_events definition

-- Drop table

-- DROP TABLE public.shipment_events;

CREATE TABLE public.shipment_events (
	event_id int8 GENERATED ALWAYS AS IDENTITY( INCREMENT BY 1 MINVALUE 1 MAXVALUE 9223372036854775807 START 1 CACHE 1 NO CYCLE) NOT NULL,
	shipment_id int8 NOT NULL,
	event_type varchar(100) NOT NULL,
	event_description text NULL,
	event_location varchar(150) NULL,
	event_time timestamp NOT NULL,
	created_at timestamp DEFAULT CURRENT_TIMESTAMP NULL,
	CONSTRAINT shipment_events_event_id_not_null NOT NULL event_id,
	CONSTRAINT shipment_events_event_time_not_null NOT NULL event_time,
	CONSTRAINT shipment_events_event_type_not_null NOT NULL event_type,
	CONSTRAINT shipment_events_pkey PRIMARY KEY (event_id),
	CONSTRAINT shipment_events_shipment_id_not_null NOT NULL shipment_id,
	CONSTRAINT fk_event_shipment FOREIGN KEY (shipment_id) REFERENCES public.shipments(shipment_id)
);
CREATE INDEX idx_events_shipment ON public.shipment_events USING btree (shipment_id);


-- public.sensor_readings_cleaned definition

-- Drop table

-- DROP TABLE public.sensor_readings_cleaned;

CREATE TABLE public.sensor_readings_cleaned (
	reading_id int8 GENERATED ALWAYS AS IDENTITY( INCREMENT BY 1 MINVALUE 1 MAXVALUE 9223372036854775807 START 1 CACHE 1 NO CYCLE) NOT NULL,
	raw_reading_id int8 NOT NULL,
	shipment_id int8 NOT NULL,
	sensor_id int8 NULL,
	temperature_c numeric(6, 2) NOT NULL,
	humidity_percent numeric(6, 2) NULL,
	latitude numeric(9, 6) NULL,
	longitude numeric(9, 6) NULL,
	recorded_at timestamp NOT NULL,
	processed_at timestamp DEFAULT CURRENT_TIMESTAMP NULL,
	CONSTRAINT chk_clean_humidity CHECK (((humidity_percent >= (0)::numeric) AND (humidity_percent <= (100)::numeric))),
	CONSTRAINT chk_clean_latitude CHECK (((latitude >= ('-90'::integer)::numeric) AND (latitude <= (90)::numeric))),
	CONSTRAINT chk_clean_longitude CHECK (((longitude >= ('-180'::integer)::numeric) AND (longitude <= (180)::numeric))),
	CONSTRAINT sensor_readings_cleaned_pkey PRIMARY KEY (reading_id),
	CONSTRAINT sensor_readings_cleaned_raw_reading_id_key UNIQUE (raw_reading_id),
	CONSTRAINT sensor_readings_cleaned_raw_reading_id_not_null NOT NULL raw_reading_id,
	CONSTRAINT sensor_readings_cleaned_reading_id_not_null NOT NULL reading_id,
	CONSTRAINT sensor_readings_cleaned_recorded_at_not_null NOT NULL recorded_at,
	CONSTRAINT sensor_readings_cleaned_shipment_id_not_null NOT NULL shipment_id,
	CONSTRAINT sensor_readings_cleaned_temperature_c_not_null NOT NULL temperature_c,
	CONSTRAINT fk_clean_raw FOREIGN KEY (raw_reading_id) REFERENCES public.sensor_readings_raw(raw_reading_id),
	CONSTRAINT fk_clean_sensor FOREIGN KEY (sensor_id) REFERENCES public.sensors(sensor_id),
	CONSTRAINT fk_clean_shipment FOREIGN KEY (shipment_id) REFERENCES public.shipments(shipment_id)
);
CREATE INDEX idx_clean_recorded_at ON public.sensor_readings_cleaned USING btree (recorded_at);
CREATE INDEX idx_clean_shipment ON public.sensor_readings_cleaned USING btree (shipment_id);


-- public.alerts definition

-- Drop table

-- DROP TABLE public.alerts;

CREATE TABLE public.alerts (
	alert_id int8 GENERATED ALWAYS AS IDENTITY( INCREMENT BY 1 MINVALUE 1 MAXVALUE 9223372036854775807 START 1 CACHE 1 NO CYCLE) NOT NULL,
	shipment_id int8 NOT NULL,
	reading_id int8 NULL,
	alert_type varchar(100) NOT NULL,
	severity varchar(20) NOT NULL,
	alert_message text NOT NULL,
	triggered_temperature numeric(6, 2) NULL,
	alert_status varchar(30) DEFAULT 'Open'::character varying NULL,
	triggered_at timestamp DEFAULT CURRENT_TIMESTAMP NULL,
	resolved_at timestamp NULL,
	CONSTRAINT alerts_alert_id_not_null NOT NULL alert_id,
	CONSTRAINT alerts_alert_message_not_null NOT NULL alert_message,
	CONSTRAINT alerts_alert_type_not_null NOT NULL alert_type,
	CONSTRAINT alerts_pkey PRIMARY KEY (alert_id),
	CONSTRAINT alerts_severity_not_null NOT NULL severity,
	CONSTRAINT alerts_shipment_id_not_null NOT NULL shipment_id,
	CONSTRAINT chk_alert_severity CHECK (((severity)::text = ANY ((ARRAY['Low'::character varying, 'Medium'::character varying, 'High'::character varying, 'Critical'::character varying])::text[]))),
	CONSTRAINT chk_alert_status CHECK (((alert_status)::text = ANY ((ARRAY['Open'::character varying, 'Acknowledged'::character varying, 'Resolved'::character varying])::text[]))),
	CONSTRAINT fk_alert_reading FOREIGN KEY (reading_id) REFERENCES public.sensor_readings_cleaned(reading_id),
	CONSTRAINT fk_alert_shipment FOREIGN KEY (shipment_id) REFERENCES public.shipments(shipment_id)
);
CREATE INDEX idx_alerts_shipment ON public.alerts USING btree (shipment_id);
CREATE INDEX idx_alerts_status ON public.alerts USING btree (alert_status);