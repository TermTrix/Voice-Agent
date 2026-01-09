# PHONYls

server:
	cd agent && uvicorn app.server:socket_app --reload

next:
	cd termtrix && npm run dev

	