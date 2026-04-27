const { ApolloServer, gql } = require('apollo-server');
const { Pool } = require('pg');

const pool = new Pool({
  user: 'admin',
  host: '127.0.0.1',
  database: 'universidad',
  password: 'admin123',
  port: 5432,
});

const typeDefs = gql`
  type Estudiante {
    snum: String
    nombre: String
    dni: String
  }

  type Query {
    estudiantes: [Estudiante]
    estudiante(snum: String!): Estudiante
  }

  type Mutation {
    crearEstudiante(snum: String!, nombre: String!, dni: String!): Estudiante
  }
`;

const resolvers = {
  Query: {
    estudiantes: async () => {
      // Al consultar, verás el hash ($2a$06...) confirmando que está cifrado
      const res = await pool.query('SELECT snum, nombre, dni FROM estudiantes');
      return res.rows;
    },
    estudiante: async (_, { snum }) => {
      const res = await pool.query(
        'SELECT snum, nombre, dni FROM estudiantes WHERE snum=$1',
        [snum]
      );
      return res.rows[0];
    }
  },

  Mutation: {
    crearEstudiante: async (_, { snum, nombre, dni }) => {
      // Aquí aplicamos el cifrado en tiempo real desde la API
      await pool.query(
        "INSERT INTO estudiantes (snum, nombre, dni) VALUES ($1, $2, crypt($3, gen_salt('bf')))",
        [snum, nombre, dni]
      );
      return { snum, nombre, dni: "Dato cifrado en base de datos" };
    }
  }
};

const server = new ApolloServer({ typeDefs, resolvers });

server.listen().then(({ url }) => {
  console.log(`🚀 Servidor listo en ${url}`);
});
