package main
type Server struct {
	port int
}
type Handler interface { Serve() }
type ID string
func NewServer(port int) *Server {
	return &Server{port: port}
}
func (s *Server) Start() error {
	s := "func fake() {"
	return nil
}
