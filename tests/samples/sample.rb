module Game
  class Player
    def initialize(name)
      @name = name
    end
    def alive?
      true
    end
    def self.create
      new("x")
    end
  end
end
